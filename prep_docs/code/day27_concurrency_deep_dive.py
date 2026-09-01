"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day27_concurrency_deep_dive.py   (executes embedded tests via a no-dep shim)
"""

import threading

class ReadWriteLock:
    """Many readers OR one writer. Writer-preference prevents writer starvation."""
    def __init__(self) -> None:
        self._cond = threading.Condition()
        self._readers = 0
        self._writer = False
        self._writers_waiting = 0

    def acquire_read(self) -> None:
        with self._cond:
            # Wait while a writer holds it OR writers are queued (writer-preference).
            while self._writer or self._writers_waiting > 0:
                self._cond.wait()
            self._readers += 1

    def release_read(self) -> None:
        with self._cond:
            self._readers -= 1
            if self._readers == 0:
                self._cond.notify_all()

    def acquire_write(self) -> None:
        with self._cond:
            self._writers_waiting += 1
            while self._writer or self._readers > 0:
                self._cond.wait()
            self._writers_waiting -= 1
            self._writer = True

    def release_write(self) -> None:
        with self._cond:
            self._writer = False
            self._cond.notify_all()

    # Context-manager sugar
    class _ReadCtx:
        def __init__(self, rw): self._rw = rw
        def __enter__(self): self._rw.acquire_read()
        def __exit__(self, *a): self._rw.release_read()
    class _WriteCtx:
        def __init__(self, rw): self._rw = rw
        def __enter__(self): self._rw.acquire_write()
        def __exit__(self, *a): self._rw.release_write()

    def read_locked(self): return self._ReadCtx(self)
    def write_locked(self): return self._WriteCtx(self)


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
