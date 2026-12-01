import copy, unittest
from solution import topo_layers, CycleError

class T(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(topo_layers({}), [])

    def test_chain(self):
        self.assertEqual(topo_layers({"c": ["b"], "b": ["a"]}), [["a"], ["b"], ["c"]])

    def test_dependency_only_names_are_tasks(self):
        self.assertEqual(topo_layers({"app": ["lib", "util"]}), [["lib", "util"], ["app"]])

    def test_lowest_layer_rule(self):
        d = {"d": ["a", "c"], "c": ["b"], "b": ["a"], "e": ["a"]}
        self.assertEqual(topo_layers(d), [["a"], ["b", "e"], ["c"], ["d"]])

    def test_layer_k_needs_a_dependency_in_k_minus_1(self):
        d = {"x": ["a", "b"], "b": ["a"]}
        self.assertEqual(topo_layers(d), [["a"], ["b"], ["x"]])

    def test_sorted_inside_layer(self):
        d = {"z": [], "m": [], "b": [], "t": ["z", "m", "b"]}
        self.assertEqual(topo_layers(d), [["b", "m", "z"], ["t"]])

    def test_duplicates_in_list(self):
        self.assertEqual(topo_layers({"b": ["a", "a", "a"]}), [["a"], ["b"]])

    def test_input_not_modified(self):
        d = {"b": ["a", "a"], "c": ["b"]}
        before = copy.deepcopy(d)
        topo_layers(d)
        self.assertEqual(d, before)

    def test_self_dependency(self):
        with self.assertRaises(CycleError) as cm:
            topo_layers({"a": ["a"]})
        self.assertEqual(cm.exception.cycle, ["a"])
        self.assertIsInstance(cm.exception, ValueError)

    def test_cycle_rotated_to_smallest(self):
        with self.assertRaises(CycleError) as cm:
            topo_layers({"c": ["a"], "a": ["b"], "b": ["c"]})
        self.assertEqual(cm.exception.cycle, ["a", "b", "c"])

    def test_cycle_direction_is_dependency_order(self):
        with self.assertRaises(CycleError) as cm:
            topo_layers({"b": ["c"], "c": ["a"], "a": ["b"]})
        self.assertEqual(cm.exception.cycle, ["a", "b", "c"])
        with self.assertRaises(CycleError) as cm:
            topo_layers({"a": ["c"], "c": ["b"], "b": ["a"]})
        self.assertEqual(cm.exception.cycle, ["a", "c", "b"])

    def test_tasks_hanging_off_cycle_are_not_in_it(self):
        d = {"x": ["p"], "p": ["q"], "q": ["p"], "y": ["x"], "ok": []}
        with self.assertRaises(CycleError) as cm:
            topo_layers(d)
        self.assertEqual(cm.exception.cycle, ["p", "q"])

    def test_large_chain_no_recursion_error(self):
        d = {f"n{i:05d}": [f"n{i - 1:05d}"] for i in range(1, 3000)}
        out = topo_layers(d)
        self.assertEqual(len(out), 3000)

if __name__ == "__main__":
    unittest.main()
