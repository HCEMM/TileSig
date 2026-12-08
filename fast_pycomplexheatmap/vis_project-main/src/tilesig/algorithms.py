"""Local explicit algorithm registries; no global plugins or hidden fallback."""
from copy import deepcopy
from scipy import sparse
from .algorithm_types import AlgorithmInput, AlgorithmResult, check_budget


class AlgorithmRegistry:
    def __init__(self, *, builtins=True):
        self._entries = {}
        if builtins:
            from .algorithm_adapters import install_builtins
            install_builtins(self)

    def register(self, name, runner, *, kind='clustering', input_kinds=('matrix',), supports_sparse=False):
        if not isinstance(name, str) or not name: raise ValueError('algorithm name must be a nonempty string')
        if kind not in ('clustering','reduction'): raise ValueError('kind must be clustering or reduction')
        if (kind,name) in self._entries: raise ValueError(f'{kind} algorithm {name!r} is already registered')
        if not callable(runner): raise TypeError('runner must be callable')
        input_kinds = tuple(input_kinds)
        if not input_kinds or any(k not in ('matrix','embedding','graph') for k in input_kinds): raise ValueError('invalid supported input kinds')
        self._entries[kind,name] = (runner,input_kinds,bool(supports_sparse))
        return self

    def available(self, *, kind=None):
        return tuple({'name':n,'kind':k,'input_kinds':v[1],'supports_sparse':v[2]} for (k,n),v in sorted(self._entries.items()) if kind is None or k==kind)

    def run(self, data, name, *, kind='clustering', parameters=None, **input_options):
        if (kind,name) not in self._entries: raise ValueError(f'Unknown {kind} algorithm {name!r}')
        if isinstance(data, AlgorithmInput):
            if input_options: raise ValueError('input options conflict with an existing AlgorithmInput snapshot')
            inp = data
        else: inp = AlgorithmInput(data, **input_options)
        runner, kinds, supports_sparse = self._entries[kind,name]
        if inp.input_kind not in kinds: raise ValueError(f'{name} does not support input_kind={inp.input_kind}')
        if sparse.issparse(inp._data) and not supports_sparse: raise ValueError(f'{name} does not support sparse input')
        result = runner(inp, deepcopy(dict(parameters or {})))
        if not isinstance(result, AlgorithmResult): raise TypeError('runner must return AlgorithmResult')
        if result.kind != kind: raise ValueError('runner result kind does not match registered kind')
        n=len(result.item_ids)
        check_budget(128*n + (0 if result._embedding is None else result._embedding.nbytes*3) + (0 if result._linkage is None else result._linkage.nbytes*3), inp.max_bytes)
        result=result.align(inp.item_ids)
        report=result.report
        report.setdefault('backend','custom runner (unreported)')
        report.update(registered_name=name,registered_kind=kind,input_random_state=inp.random_state)
        report.setdefault('input',inp.report)
        return AlgorithmResult(result.item_ids,order=result.order,labels=result.labels,
            linkage=result.linkage,embedding=result.embedding,kind=result.kind,
            method=result.method,parameters=result.parameters,random_state=result.random_state,report=report)


def run_algorithm(data, name, *, kind='clustering', parameters=None, registry=None, **input_options):
    """Run one named method; raw data creates a fresh owned input snapshot."""
    if registry is None: registry = AlgorithmRegistry()
    if not isinstance(registry, AlgorithmRegistry): raise TypeError('registry must be AlgorithmRegistry')
    return registry.run(data, name, kind=kind, parameters=parameters, **input_options)
