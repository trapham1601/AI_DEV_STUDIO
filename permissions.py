"""Per-job permission profiles. Legacy requests preserve old checkpoint identities.
Full access is a workflow policy, NOT an OS sandbox.
"""
MODES = ('readonly', 'workspace', 'full')
LABELS = {'readonly':'Chỉ đọc', 'workspace':'Workspace', 'full':'Full Access'}


def mode(req):
    v = req.get('access_mode', 'workspace')
    if v not in MODES:
        raise ValueError('Invalid access mode')
    if v == 'readonly' and (req.get('allow_commands') or req.get('auto_push') or req.get('test') or req.get('research_packages') or req.get('research_artifacts')):
        raise ValueError('Read-only does not allow terminal, test, downloads, installs or push')
    if v == 'full' and not (req.get('allow_commands') and req.get('research')):
        raise ValueError('Full Access requires terminal and Research enabled')
    return v
