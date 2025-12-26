import math
import numpy as np
from typing import Dict, List, Optional, Tuple
from loguru import logger

# Fee tiers for OKX - based on documentation
OKX_FEE_TIERS = {
    "VIP0": {"maker": 0.0008, "taker": 0.0010},
    "VIP1": {"maker": 0.0007, "taker": 0.0009},
    "VIP2": {"maker": 0.0006, "taker": 0.0008},
    "VIP3": {"maker": 0.0005, "taker": 0.0007},
    "VIP4": {"maker": 0.0003, "taker": 0.0005},
    "VIP5": {"maker": 0.0000, "taker": 0.0003},
}


class SlippageModel:
    """Linear regression model for estimating slippage"""

    def __init__(self):
        # Coefficients for slippage estimation based on:
        # y = a*order_size + b*volatility + c*liquidity_ratio + d
        self.coefs = {
            "size": 0.0012,  # a: coefficient for order size (as % of liquidity)
            "volatility": 0.05,  # b: coefficient for market volatility
            "liquidity": -0.003,  # c: coefficient for liquidity ratio
            "intercept": 0.01,  # d: base slippage
        }

    def predict_slippage(
        self, 
        order_size_usd: float, 
        volatility: float, 
        available_liquidity: float,
        is_buy: bool = True
    ) -> float:
        """
        Predict slippage using linear regression model
        
        Args:
            order_size_usd: Order size in USD
            volatility: Market volatility (%)
            available_liquidity: Available liquidity in USD on the relevant side
            is_buy: True for buy orders, False for sell orders
            
        Returns:
            float: Estimated slippage percentage
        """
        if order_size_usd <= 0 or available_liquidity <= 0:
            return 0
            
        # Normalize size as percentage of available liquidity
        size_pct = order_size_usd / available_liquidity * 100
        
        # Apply linear model
        slippage = (
            self.coefs["size"] * size_pct +
            self.coefs["volatility"] * volatility +
            self.coefs["liquidity"] * (1 / (size_pct + 1)) +
            self.coefs["intercept"]
        )
        
        # Ensure slippage is not negative
        return max(0, slippage)


class FeeModel:
    """Fee calculation model"""
    
    def __init__(self, exchange: str = "okx"):
        self.exchange = exchange
        self.fee_tiers = OKX_FEE_TIERS
        
    def calculate_fees(
        self, 
        order_size_usd: float, 
        fee_tier: str = "VIP0", 
        maker_ratio: float = 0.0
    ) -> Tuple[float, float, float]:
        """
        Calculate trading fees based on order size and fee tier
        
        Args:
            order_size_usd: Order size in USD
            fee_tier: Fee tier (e.g., "VIP0", "VIP1", etc.)
            maker_ratio: Percentage of order executed as maker (0.0-1.0)
            
        Returns:
            Tuple[float, float, float]: (maker_fee, taker_fee, total_fee) in USD
        """
        if order_size_usd <= 0:
            return 0.0, 0.0, 0.0
            
        if fee_tier not in self.fee_tiers:
            logger.warning(f"Unknown fee tier: {fee_tier}, using VIP0")
            fee_tier = "VIP0"
            
        tier_info = self.fee_tiers[fee_tier]
        maker_fee_rate = tier_info["maker"]
        taker_fee_rate = tier_info["taker"]
        
        # Clamp maker_ratio to 0-1 range
        maker_ratio = max(0.0, min(1.0, maker_ratio))
        taker_ratio = 1.0 - maker_ratio
        
        # Calculate fees
        maker_fee = order_size_usd * maker_ratio * maker_fee_rate
        taker_fee = order_size_usd * taker_ratio * taker_fee_rate
        total_fee = maker_fee + taker_fee
        
        return maker_fee, taker_fee, total_fee


class AlmgrenChrissModel:
    """Almgren-Chriss market impact model"""

    def __init__(self):
        # Parameters for the Almgren-Chriss model
        # These would typically be calibrated based on historical data
        self.temporary_impact = 0.1  # Temporary impact factor
        self.permanent_impact = 0.2  # Permanent impact factor
        self.market_vol = 0.01       # Market volatility (daily)
        
    def calculate_market_impact(
        self,
        order_size_usd: float,
        market_volume_usd: float,
        volatility: float = None,
        available_liquidity: float = None,
        mid_price: float = None
    ) -> Tuple[float, float, float]:
        """
        Calculate market impact using the Almgren-Chriss model
        
        Args:
            order_size_usd: Order size in USD
            market_volume_usd: Market daily volume in USD
            volatility: Market volatility (optional)
            available_liquidity: Available liquidity (optional)
            mid_price: Mid price (optional)
            
        Returns:
            Tuple[float, float, float]: (temporary_impact, permanent_impact, total_impact) in percentage
        """
        if order_size_usd <= 0 or market_volume_usd <= 0:
            return 0.0, 0.0, 0.0
        
        # Set volatility if provided
        if volatility is not None:
            self.market_vol = volatility / 100  # Convert from percentage
            
        # Calculate order size as a fraction of daily volume
        order_size_fraction = order_size_usd / market_volume_usd
        
        # Calculate temporary impact (immediate price movement)
        # Formula: temporary_impact = sigma * sqrt(order_size / daily_volume)
        temp_impact = self.market_vol * math.sqrt(order_size_fraction) * self.temporary_impact
        
        # Calculate permanent impact (lasting price movement)
        # Formula: permanent_impact = gamma * (order_size / daily_volume)
        perm_impact = order_size_fraction * self.permanent_impact
        
        # Total impact
        total_impact = temp_impact + perm_impact
        
        # Convert to percentage
        temp_impact_pct = temp_impact * 100
        perm_impact_pct = perm_impact * 100
        total_impact_pct = total_impact * 100
        
        return temp_impact_pct, perm_impact_pct, total_impact_pct


class MakerTakerModel:
    """Logistic regression model for predicting maker/taker ratio"""
    
    def __init__(self):
        # Parameters for logistic regression model
        # These would typically be calibrated using historical data
        self.coefs = {
            "size": -0.5,           # Coefficient for order size
            "volatility": -0.2,     # Coefficient for market volatility
            "spread": 2.0,          # Coefficient for spread
            "intercept": -0.5,      # Intercept term
        }
        
    def predict_maker_ratio(
        self,
        order_size_usd: float,
        volatility: float,
        spread_bps: float,
        available_liquidity: float
    ) -> float:
        """
        Predict the maker/taker ratio using logistic regression
        
        Args:
            order_size_usd: Order size in USD
            volatility: Market volatility (%)
            spread_bps: Spread in basis points
            available_liquidity: Available liquidity in USD
            
        Returns:
            float: Estimated maker ratio (0.0-1.0)
        """
        if order_size_usd <= 0 or available_liquidity <= 0:
            return 0.0
            
        # Normalize features
        size_pct = order_size_usd / available_liquidity * 100
        
        # Apply logistic regression model
        logit = (
            self.coefs["size"] * math.log(size_pct + 1) +
            self.coefs["volatility"] * volatility +
            self.coefs["spread"] * spread_bps / 100 +
            self.coefs["intercept"]
        )
        
        # Calculate probability using sigmoid function
        maker_ratio = 1.0 / (1.0 + math.exp(-logit))
        
        # Ensure ratio is within valid range
        return max(0.0, min(1.0, maker_ratio))


class TotalCostModel:
    """Aggregation of all cost models"""
    
    def __init__(self):
        self.slippage_model = SlippageModel()
        self.fee_model = FeeModel()
        self.market_impact_model = AlmgrenChrissModel()
        self.maker_taker_model = MakerTakerModel()
        
    def calculate_total_cost(
        self,
        order_size_usd: float,
        volatility: float,
        available_liquidity: float,
        market_volume_usd: float,
        mid_price: float,
        fee_tier: str = "VIP0",
        is_buy: bool = True,
        spread_bps: float = None
    ) -> Dict:
        """
        Calculate all cost components and total cost
        
        Args:
            order_size_usd: Order size in USD
            volatility: Market volatility (%)
            available_liquidity: Available liquidity in USD
            market_volume_usd: Daily market volume in USD
            mid_price: Mid price
            fee_tier: Fee tier (e.g., "VIP0")
            is_buy: True for buy, False for sell
            spread_bps: Spread in basis points (optional)
            
        Returns:
            Dict: Dictionary with all cost components
        """
        # Calculate spread_bps if not provided
        if spread_bps is None and mid_price > 0:
            # Assume a default value proportional to volatility
            spread_bps = volatility * 2
            
        # Predict maker/taker ratio
        maker_ratio = self.maker_taker_model.predict_maker_ratio(
            order_size_usd, volatility, spread_bps, available_liquidity
        )
        
        # Calculate slippage
        slippage_pct = self.slippage_model.predict_slippage(
            order_size_usd, volatility, available_liquidity, is_buy
        )
        slippage_usd = order_size_usd * slippage_pct / 100
        
        # Calculate fees
        maker_fee, taker_fee, total_fee = self.fee_model.calculate_fees(
            order_size_usd, fee_tier, maker_ratio
        )
        
        # Calculate market impact
        temp_impact, perm_impact, total_impact = self.market_impact_model.calculate_market_impact(
            order_size_usd, market_volume_usd, volatility, available_liquidity, mid_price
        )
        impact_usd = order_size_usd * total_impact / 100
        
        # Calculate net cost
        net_cost_usd = slippage_usd + total_fee + impact_usd
        net_cost_pct = net_cost_usd / order_size_usd * 100 if order_size_usd > 0 else 0
        
        return {
            "slippage_pct": slippage_pct,
            "slippage_usd": slippage_usd,
            "maker_fee_usd": maker_fee,
            "taker_fee_usd": taker_fee,
            "total_fee_usd": total_fee,
            "temporary_impact_pct": temp_impact,
            "permanent_impact_pct": perm_impact,
            "total_impact_pct": total_impact,
            "impact_usd": impact_usd,
            "net_cost_usd": net_cost_usd,
            "net_cost_pct": net_cost_pct,
            "maker_ratio": maker_ratio,
            "taker_ratio": 1.0 - maker_ratio,
        } 