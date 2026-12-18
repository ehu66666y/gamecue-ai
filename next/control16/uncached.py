"""Restore the input discarded by the unindexed managed line reader on an early return."""
import conversation


def restore(files):
    # The indexed runtime reuses Normalize(input) from ReadLine. Its plain
    # counterpart does not cache the value when it rejects reported speech.
    path = "CSharp/Runtime/Decision.cs"
    src = files[path].decode("utf8")
    marker = '                if (parsed==null && response.Route=="none" && response.Reason=="observed" &&'
    if src.count(marker) != 1 or "string foldedRequest = null;" not in src:
        raise ValueError("Apply only to the uncached reference")
    src = src.replace(marker, '''                if (parsed==null && response.Route=="none" && response.Reason=="observed" &&
                    input!=null && input.Length<=256)
                    s=Normalize(input);
''' + marker)
    return conversation.manifest({**files, path:src.encode("utf8")})
