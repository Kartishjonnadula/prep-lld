"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day48_crosscutting_patterns_review.py   (executes embedded tests via a no-dep shim)
"""

from abc import ABC, abstractmethod

class PaymentGateway(ABC):
    @abstractmethod
    def charge(self, amount: float, token: str) -> str: ...

class StripeAdapter(PaymentGateway):
    def charge(self, amount, token):
        r = stripe.PaymentIntent.create(amount=amount, source=token)
        return r.id

class AdyenAdapter(PaymentGateway):
    def charge(self, amount, token):
        r = adyen.payments({"amount": amount, "paymentMethod": token})
        return r["pspReference"]

class PaymentService:
    def __init__(self, gateway: PaymentGateway):   # inject; Strategy selection
        self._gateway = gateway
    def pay(self, amount: float, token: str) -> str:
        return self._gateway.charge(amount, token)


# --- minimal no-dependency test shim (auto-appended for standalone running) ---
if __name__ == "__main__":
    import sys, types, traceback, inspect
    _g = dict(globals())
    _tests = [(_n,_f) for _n,_f in _g.items()
              if _n.startswith("test_") and callable(_f)]
    if not _tests:
        print("module imported OK (no test_ functions found).")
    else:
        _passed=_failed=0
        for _n,_f in _tests:
            try:
                if len(inspect.signature(_f).parameters)==0:
                    _f()
                    _passed+=1; print(f"PASS {_n}")
                else:
                    print(f"SKIP {_n} (needs fixtures)")
            except Exception:
                _failed+=1; print(f"FAIL {_n}"); traceback.print_exc()
        print(f"\n{_passed} passed, {_failed} failed")
        sys.exit(1 if _failed else 0)
