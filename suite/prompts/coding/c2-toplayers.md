Write a Python 3.12 module, standard library only, that defines the following.

```
class CycleError(ValueError): ...       # has an attribute  .cycle : list[str]
def topo_layers(deps: dict[str, list[str]]) -> list[list[str]]
```

`deps` maps a task name to the list of task names it depends on ("a": ["b"] means a needs b first). `topo_layers` groups all tasks into layers:

1. Every name that appears anywhere, as a key or inside a dependency list, is a task. A name that is only ever listed as a dependency is a task with no dependencies.
2. Layer 0 holds the tasks with no dependencies. A task is in layer `k` when all of its dependencies are in layers below `k` and at least one of them is in layer `k - 1`, so every task sits in the lowest layer it can.
3. Inside a layer the names are sorted alphabetically (plain string order). The result is a list of layers; an empty `deps` gives `[]`.
4. A repeated name inside one dependency list counts once. The input dictionary and its lists must not be modified.
5. If the dependencies contain a cycle (a task that depends on itself counts as a cycle of length 1), raise `CycleError` whose `.cycle` is the list of the tasks on the cycle in dependency order (each name depends on the next, the last on the first), rotated so that it starts with the alphabetically smallest name on the cycle. The `ValueError` message may say anything. Tasks that merely depend on a cycle are not part of it. Tests use inputs with at most one cycle.

Your reply must contain exactly one fenced code block, tagged `python`, with the complete module. No tests, no example usage, no other fenced code blocks. Explain nothing after the block.
