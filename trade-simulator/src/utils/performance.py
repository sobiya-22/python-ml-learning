import time
import statistics
from typing import Dict, List, Optional
from loguru import logger


class PerformanceTracker:
    """Utility for tracking and reporting performance metrics"""
    
    def __init__(self, max_samples: int = 100):
        """
        Initialize the performance tracker
        
        Args:
            max_samples: Maximum number of samples to keep for each metric
        """
        self.max_samples = max_samples
        self.metrics: Dict[str, List[float]] = {}
        self.start_times: Dict[str, float] = {}
    
    def start_timer(self, name: str):
        """
        Start timing a specific operation
        
        Args:
            name: Operation name
        """
        self.start_times[name] = time.time()
    
    def stop_timer(self, name: str) -> Optional[float]:
        """
        Stop timing an operation and record the duration
        
        Args:
            name: Operation name
            
        Returns:
            float: The duration in milliseconds, or None if the timer wasn't started
        """
        if name not in self.start_times:
            logger.warning(f"Timer '{name}' was not started")
            return None
        
        end_time = time.time()
        start_time = self.start_times.pop(name)
        duration_ms = (end_time - start_time) * 1000
        
        if name not in self.metrics:
            self.metrics[name] = []
        
        self.metrics[name].append(duration_ms)
        
        # Limit samples
        if len(self.metrics[name]) > self.max_samples:
            self.metrics[name].pop(0)
        
        return duration_ms
    
    def record_value(self, name: str, value: float):
        """
        Record a value for a specific metric
        
        Args:
            name: Metric name
            value: Metric value
        """
        if name not in self.metrics:
            self.metrics[name] = []
        
        self.metrics[name].append(value)
        
        # Limit samples
        if len(self.metrics[name]) > self.max_samples:
            self.metrics[name].pop(0)
    
    def get_average(self, name: str) -> Optional[float]:
        """
        Get the average value for a metric
        
        Args:
            name: Metric name
            
        Returns:
            float: Average value, or None if no samples exist
        """
        if name not in self.metrics or not self.metrics[name]:
            return None
        
        return sum(self.metrics[name]) / len(self.metrics[name])
    
    def get_median(self, name: str) -> Optional[float]:
        """
        Get the median value for a metric
        
        Args:
            name: Metric name
            
        Returns:
            float: Median value, or None if no samples exist
        """
        if name not in self.metrics or not self.metrics[name]:
            return None
        
        return statistics.median(self.metrics[name])
    
    def get_min(self, name: str) -> Optional[float]:
        """
        Get the minimum value for a metric
        
        Args:
            name: Metric name
            
        Returns:
            float: Minimum value, or None if no samples exist
        """
        if name not in self.metrics or not self.metrics[name]:
            return None
        
        return min(self.metrics[name])
    
    def get_max(self, name: str) -> Optional[float]:
        """
        Get the maximum value for a metric
        
        Args:
            name: Metric name
            
        Returns:
            float: Maximum value, or None if no samples exist
        """
        if name not in self.metrics or not self.metrics[name]:
            return None
        
        return max(self.metrics[name])
    
    def get_stats(self, name: str) -> Dict[str, Optional[float]]:
        """
        Get comprehensive statistics for a metric
        
        Args:
            name: Metric name
            
        Returns:
            Dict: Dictionary with statistics (min, max, avg, median)
        """
        return {
            "min": self.get_min(name),
            "max": self.get_max(name),
            "avg": self.get_average(name),
            "median": self.get_median(name),
            "count": len(self.metrics.get(name, [])),
        }
    
    def get_all_stats(self) -> Dict[str, Dict[str, Optional[float]]]:
        """
        Get statistics for all metrics
        
        Returns:
            Dict: Dictionary with statistics for all metrics
        """
        return {name: self.get_stats(name) for name in self.metrics} 