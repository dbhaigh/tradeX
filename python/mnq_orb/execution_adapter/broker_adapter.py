"""
Broker execution adapter base class.

Abstract contract for generic broker API integrations, built on the shared
ExecutionAdapter interface (ExecutionResult, OrderState).
"""

from . import ExecutionAdapter


class BrokerExecutionAdapter(ExecutionAdapter):
    """Abstract base class for concrete broker execution adapters.

    Subclasses implement connect/disconnect/place_order/cancel_order/etc.
    against a specific broker API. The shared OrderState and ExecutionResult
    types keep order bookkeeping uniform across backends.
    """