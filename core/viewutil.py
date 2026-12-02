from django.contrib import messages

from tracking.services import WorkflowError


def run_action(request, fn, success, *args, **kwargs):
    """Run a workflow service call; show its business-rule error instead of crashing."""
    try:
        fn(*args, **kwargs)
    except WorkflowError as exc:
        messages.error(request, str(exc))
        return False
    messages.success(request, success)
    return True
