from typing import Any, Callable, Dict, Type, TypeVar, get_type_hints
import inspect

T = TypeVar('T')


class DIContainer:
    """Simple dependency injection container"""
    
    def __init__(self):
        self._services: Dict[Type, Any] = {}
        self._factories: Dict[Type, Callable] = {}
        self._singletons: Dict[Type, Any] = {}
    
    def register_singleton(self, interface: Type[T], implementation: Type[T]) -> None:
        """Register a service as singleton (one instance for the lifetime of container)"""
        self._services[interface] = implementation
        self._factories[interface] = self._create_factory(implementation)
    
    def register_transient(self, interface: Type[T], implementation: Type[T]) -> None:
        """Register a service as transient (new instance every time)"""
        self._services[interface] = implementation
        # Don't cache in _singletons for transient services
    
    def register_instance(self, interface: Type[T], instance: T) -> None:
        """Register a specific instance"""
        self._singletons[interface] = instance
    
    def register_factory(self, interface: Type[T], factory: Callable[[], T]) -> None:
        """Register a factory function for creating instances"""
        self._factories[interface] = factory
    
    def get(self, service_type: Type[T]) -> T:
        """Get an instance of the requested service"""
        # Check if we have a cached singleton
        if service_type in self._singletons:
            return self._singletons[service_type]
        
        # Check if we have a factory
        if service_type in self._factories:
            instance = self._factories[service_type]()
            # Cache singletons
            if service_type in self._services:
                self._singletons[service_type] = instance
            return instance
        
        # Check if we have a registered implementation
        if service_type in self._services:
            implementation = self._services[service_type]
            instance = self._create_instance(implementation)
            # Cache singletons
            self._singletons[service_type] = instance
            return instance
        
        # Try to create directly if it's a concrete class
        try:
            return self._create_instance(service_type)
        except Exception as e:
            raise ValueError(f"Cannot resolve service of type {service_type.__name__}: {e}")
    
    def _create_factory(self, implementation: Type) -> Callable:
        """Create a factory function for the given implementation"""
        def factory():
            return self._create_instance(implementation)
        return factory
    
    def _create_instance(self, implementation: Type) -> Any:
        """Create an instance with dependency injection"""
        # Get constructor signature
        init_method = implementation.__init__
        signature = inspect.signature(init_method)
        
        # Prepare arguments for constructor
        kwargs = {}
        for param_name, param in signature.parameters.items():
            if param_name == 'self':
                continue
            
            # Get parameter type
            param_type = param.annotation
            if param_type == inspect.Parameter.empty:
                raise ValueError(f"Parameter '{param_name}' in {implementation.__name__} has no type annotation")
            
            # Resolve dependency
            if param.default != inspect.Parameter.empty:
                # Optional parameter - try to resolve, but use default if not available
                try:
                    kwargs[param_name] = self.get(param_type)
                except ValueError:
                    # Use default value if dependency cannot be resolved
                    pass
            else:
                # Required parameter
                kwargs[param_name] = self.get(param_type)
        
        return implementation(**kwargs)
    
    def has(self, service_type: Type) -> bool:
        """Check if a service is registered"""
        return (service_type in self._services or 
                service_type in self._singletons or 
                service_type in self._factories)