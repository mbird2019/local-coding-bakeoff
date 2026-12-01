import threading, unittest
from solution import RateLimiter

class T(unittest.TestCase):
    def test_basic_accept_and_reject(self):
        r = RateLimiter(3, 10.0)
        self.assertEqual(r.allow("a", 1, 0.0), (True, 0.0))
        self.assertEqual(r.allow("a", 1, 1.0), (True, 0.0))
        self.assertEqual(r.allow("a", 1, 2.0), (True, 0.0))
        ok, ra = r.allow("a", 1, 3.0)
        self.assertFalse(ok)
        self.assertEqual(ra, 7.0)

    def test_boundary_entry_expires_exactly_at_ts_plus_window(self):
        r = RateLimiter(1, 10.0)
        self.assertTrue(r.allow("a", 1, 0.0)[0])
        self.assertFalse(r.allow("a", 1, 9.5)[0])
        self.assertTrue(r.allow("a", 1, 10.0)[0])

    def test_clients_are_independent(self):
        r = RateLimiter(1, 10.0)
        self.assertTrue(r.allow("a", 1, 0.0)[0])
        self.assertTrue(r.allow("b", 1, 0.0)[0])
        self.assertFalse(r.allow("a", 1, 1.0)[0])

    def test_cost_over_limit_is_inf_and_records_nothing(self):
        r = RateLimiter(5, 10.0)
        self.assertEqual(r.allow("a", 6, 0.0), (False, float("inf")))
        self.assertEqual(len(r), 0)
        self.assertEqual(r.allow("a", 5, 0.1), (True, 0.0))

    def test_partial_cost_rejection_and_retry_after(self):
        r = RateLimiter(10, 10.0)
        self.assertTrue(r.allow("a", 4, 0.0)[0])
        self.assertTrue(r.allow("a", 3, 2.0)[0])
        self.assertTrue(r.allow("a", 3, 4.0)[0])
        # full: 10 live. A cost-4 request needs 4 freed: the cost-4 entry at t=0 frees at 10.
        self.assertEqual(r.allow("a", 4, 5.0), (False, 5.0))
        # A cost-6 request needs 6 freed: entries at 0 (4) and 2 (3) must expire -> t=12.
        self.assertEqual(r.allow("a", 6, 5.0), (False, 7.0))
        # a cost-1 request: first entry frees 4 at t=10.
        self.assertEqual(r.allow("a", 1, 5.0), (False, 5.0))
        # rejected requests changed nothing
        self.assertTrue(r.allow("a", 4, 10.0)[0])

    def test_retry_after_is_honest(self):
        r = RateLimiter(2, 5.0)
        r.allow("a", 1, 1.0); r.allow("a", 1, 3.0)
        ok, ra = r.allow("a", 1, 3.5)
        self.assertFalse(ok)
        self.assertEqual(ra, 2.5)
        self.assertTrue(r.allow("a", 1, 3.5 + ra)[0])

    def test_len_tracks_only_clients_with_live_entries(self):
        r = RateLimiter(5, 10.0)
        r.allow("a", 1, 0.0); r.allow("b", 1, 1.0)
        self.assertEqual(len(r), 2)
        r.allow("c", 1, 10.5)      # a (ts 0) expired, b (ts 1) still live
        self.assertEqual(len(r), 2)
        r.allow("d", 1, 11.5)      # b expired
        self.assertEqual(len(r), 2)  # c and d

    def test_rejected_request_does_not_track_client(self):
        r = RateLimiter(1, 10.0)
        r.allow("x", 5, 0.0)
        self.assertEqual(len(r), 0)

    def test_memory_bounded_under_many_clients(self):
        r = RateLimiter(5, 1.0)
        for i in range(20000):
            r.allow(f"id{i}", 1, i * 0.01)
        self.assertLessEqual(len(r), 102)

    def test_clock_skew_never_goes_backwards(self):
        r = RateLimiter(1, 10.0)
        self.assertTrue(r.allow("a", 1, 100.0)[0])
        ok, ra = r.allow("a", 1, 50.0)      # clock jumped back: treated as 100.0
        self.assertFalse(ok)
        self.assertEqual(ra, 10.0)
        self.assertTrue(r.allow("a", 1, 110.0)[0])

    def test_default_now_uses_monotonic(self):
        r = RateLimiter(2, 60.0)
        a = r.allow("a"); b = r.allow("a"); c = r.allow("a")
        self.assertEqual(a, (True, 0.0)); self.assertEqual(b, (True, 0.0))
        self.assertFalse(c[0]); self.assertTrue(0 < c[1] <= 60.0)

    def test_threads_never_exceed_limit(self):
        r = RateLimiter(100, 1000.0)
        out = []
        def work():
            for _ in range(10):
                out.append(r.allow("shared", 1, 1.0)[0])
        ts = [threading.Thread(target=work) for _ in range(40)]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(sum(out), 100)

if __name__ == "__main__":
    unittest.main()
