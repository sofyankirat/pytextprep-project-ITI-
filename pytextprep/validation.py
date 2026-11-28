import inspect
from .exceptions import InvalidStepParamsError
import functools

def requires_str(func):
    # Decorator that rejects non-string input with a clear TypeError before the step runs
    # It lets us write this check once instead of repeating it inside every step
    # functools.wraps copies the original function's name and docstring to wrapper
    # so the decorated function keeps its identity so for instance lowercase.__name__ stays "lowercase"
    @functools.wraps(func) 
    def wrapper(text, *args, **kwargs):
        if not isinstance(text, str):
            raise TypeError(f"expected str, got {type(text).__name__}")
        return func(text, *args, **kwargs)
    return wrapper

# Checks that every parameter name the user passed exists in the step's signature.
# Needed because a Pipeline stores the settings and calls the step later,
# so a typo like "lenght" would otherwise fail late with a vague TypeError.
# Raises InvalidStepParamsError and lists the allowed names.
# inspect.signature follows __wrapped__ (set by functools.wraps in requires_str),
# so it sees the real parameters, not (text, *args, **kwargs).
def validate_params(step_name, func, params):
    # names of the parameters of the step without the first one (text)
    # [1:] skips "text": the Pipeline passes it to each step, so it is not a user setting
    allowed = list(inspect.signature(func).parameters)[1:]

    for key in params:
        if key not in allowed:
            raise InvalidStepParamsError(
                f"{step_name!r} got an unexpected parameter {key!r}. "
                f"Allowed parameters: {allowed}")