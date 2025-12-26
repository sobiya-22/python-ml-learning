import json
from src.models.cost_models import (
    SlippageModel, 
    FeeModel, 
    AlmgrenChrissModel, 
    MakerTakerModel, 
    TotalCostModel
)


def test_slippage_model():
    """Test the slippage model"""
    model = SlippageModel()
    
    # Test with different parameters
    test_cases = [
        {"order_size": 1000, "volatility": 5.0, "liquidity": 100000, "expected_range": (0.01, 0.5)},
        {"order_size": 10000, "volatility": 5.0, "liquidity": 100000, "expected_range": (0.1, 2.0)},
        {"order_size": 1000, "volatility": 10.0, "liquidity": 100000, "expected_range": (0.1, 1.0)},
    ]
    
    print("\n=== Slippage Model Test ===")
    for i, case in enumerate(test_cases):
        slippage = model.predict_slippage(
            case["order_size"], 
            case["volatility"], 
            case["liquidity"]
        )
        in_range = case["expected_range"][0] <= slippage <= case["expected_range"][1]
        result = "PASS" if in_range else "FAIL"
        print(f"Case {i+1}: Slippage = {slippage:.4f}% ({result})")
        print(f"  Order Size: ${case['order_size']}, Volatility: {case['volatility']}%, Liquidity: ${case['liquidity']}")


def test_fee_model():
    """Test the fee model"""
    model = FeeModel()
    
    # Test with different parameters
    test_cases = [
        {"order_size": 1000, "fee_tier": "VIP0", "maker_ratio": 0.0},
        {"order_size": 1000, "fee_tier": "VIP0", "maker_ratio": 0.5},
        {"order_size": 1000, "fee_tier": "VIP5", "maker_ratio": 0.0},
        {"order_size": 10000, "fee_tier": "VIP3", "maker_ratio": 0.7},
    ]
    
    print("\n=== Fee Model Test ===")
    for i, case in enumerate(test_cases):
        maker_fee, taker_fee, total_fee = model.calculate_fees(
            case["order_size"], 
            case["fee_tier"], 
            case["maker_ratio"]
        )
        print(f"Case {i+1}: Total Fee = ${total_fee:.4f}")
        print(f"  Maker Fee: ${maker_fee:.4f}, Taker Fee: ${taker_fee:.4f}")
        print(f"  Order Size: ${case['order_size']}, Fee Tier: {case['fee_tier']}, Maker Ratio: {case['maker_ratio']}")


def test_market_impact_model():
    """Test the market impact model"""
    model = AlmgrenChrissModel()
    
    # Test with different parameters
    test_cases = [
        {"order_size": 1000, "volume": 1000000, "volatility": 5.0},
        {"order_size": 10000, "volume": 1000000, "volatility": 5.0},
        {"order_size": 1000, "volume": 10000000, "volatility": 10.0},
    ]
    
    print("\n=== Market Impact Model Test ===")
    for i, case in enumerate(test_cases):
        temp, perm, total = model.calculate_market_impact(
            case["order_size"], 
            case["volume"], 
            case["volatility"]
        )
        print(f"Case {i+1}: Total Impact = {total:.4f}%")
        print(f"  Temporary: {temp:.4f}%, Permanent: {perm:.4f}%")
        print(f"  Order Size: ${case['order_size']}, Daily Volume: ${case['volume']}, Volatility: {case['volatility']}%")


def test_maker_taker_model():
    """Test the maker/taker model"""
    model = MakerTakerModel()
    
    # Test with different parameters
    test_cases = [
        {"order_size": 1000, "volatility": 5.0, "spread_bps": 10, "liquidity": 100000},
        {"order_size": 10000, "volatility": 5.0, "spread_bps": 10, "liquidity": 100000},
        {"order_size": 1000, "volatility": 10.0, "spread_bps": 20, "liquidity": 100000},
        {"order_size": 1000, "volatility": 5.0, "spread_bps": 30, "liquidity": 100000},
    ]
    
    print("\n=== Maker/Taker Model Test ===")
    for i, case in enumerate(test_cases):
        maker_ratio = model.predict_maker_ratio(
            case["order_size"], 
            case["volatility"], 
            case["spread_bps"], 
            case["liquidity"]
        )
        print(f"Case {i+1}: Maker Ratio = {maker_ratio:.4f}, Taker Ratio = {1-maker_ratio:.4f}")
        print(f"  Order Size: ${case['order_size']}, Volatility: {case['volatility']}%, Spread: {case['spread_bps']} bps")


def test_total_cost_model():
    """Test the total cost model"""
    model = TotalCostModel()
    
    # Test with different parameters
    test_cases = [
        {
            "order_size": 1000,
            "volatility": 5.0,
            "liquidity": 100000,
            "volume": 1000000,
            "mid_price": 50000,
            "fee_tier": "VIP0",
            "is_buy": True
        },
        {
            "order_size": 10000,
            "volatility": 7.0,
            "liquidity": 200000,
            "volume": 2000000,
            "mid_price": 50000,
            "fee_tier": "VIP3",
            "is_buy": False
        },
    ]
    
    print("\n=== Total Cost Model Test ===")
    for i, case in enumerate(test_cases):
        result = model.calculate_total_cost(
            case["order_size"],
            case["volatility"],
            case["liquidity"],
            case["volume"],
            case["mid_price"],
            case["fee_tier"],
            case["is_buy"]
        )
        
        print(f"Case {i+1}: Total Cost = ${result['net_cost_usd']:.4f} ({result['net_cost_pct']:.4f}%)")
        print(f"  Slippage: {result['slippage_pct']:.4f}% (${result['slippage_usd']:.4f})")
        print(f"  Fee: ${result['total_fee_usd']:.4f}")
        print(f"  Market Impact: {result['total_impact_pct']:.4f}% (${result['impact_usd']:.4f})")
        print(f"  Maker/Taker: {result['maker_ratio']:.2f}/{result['taker_ratio']:.2f}")
        print(f"  Order: ${case['order_size']} {'buy' if case['is_buy'] else 'sell'}, Tier: {case['fee_tier']}")


if __name__ == "__main__":
    # Run all tests
    test_slippage_model()
    test_fee_model()
    test_market_impact_model()
    test_maker_taker_model()
    test_total_cost_model() 