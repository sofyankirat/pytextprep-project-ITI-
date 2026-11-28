from .registry import get_step
from .validation import validate_params

class Pipeline:

    def __init__(self, steps):

        # Builds the pipeline from (name, params) pairs and validates every step up front
        # so a wrong step name or parameter fails here, before any text is processed

        self._steps = []

        for name, params in steps:
            params = dict(params or {})           # if the user make the params=None will be {}
            func = get_step(name)                 # fails here if the name is unknown
            validate_params(name, func, params)   # fails here if a parameter is wrong
            self._steps.append((name, func, params))

    @property
    def steps(self):
        # Read-only view of the steps as (name, params) pairs, without the functions
        return [(name, params) for name, _, params in self._steps]

    def transform(self, text, return_tokens=False):
        # Runs the text through every step in order, each step's output feeding the next
        # Returns the final string, or a list of words if return_tokens is True
        if not isinstance(text, str):
            raise TypeError(f"expected str, got {type(text).__name__}")
        for _, func, params in self._steps:
            text = func(text, **params)
        if return_tokens:
            return text.split() 
        else:
            return text

    def transform_batch(self, texts):
        # Applies transform to each text in the list and returns the results in the same order
        return [self.transform(t) for t in texts]

    def __repr__(self):
        # Readable text form of the pipeline, e.g. Pipeline([lowercase({}), stem({})])
        parts = [f"{name}({params})" for name, params in self.steps]
        return "Pipeline([" + ", ".join(parts) + "])"