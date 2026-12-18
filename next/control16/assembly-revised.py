"""Select the current request from a conversation before interpreting its arguments."""
from . import expiry, arguments, rebase, reservation, speech, relative


def refine(files, *, indexed=True):
    out = expiry.apply(files)
    out = arguments.apply(out)
    out = rebase.apply(out)
    out = reservation.apply(out)
    out = speech.apply(out)
    out = relative.apply(out)
    if indexed:
        from . import accelerate
        out = accelerate.apply(out)
    else:
        from . import uncached
        out = uncached.restore(out)
    return out
