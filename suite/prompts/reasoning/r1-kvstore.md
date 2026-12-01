A key-value store runs across 3 availability zones. Cross-zone round-trip time is 12 ms. It uses Raft with 5 replicas, 2 in zone A, 2 in zone B and 1 in zone C, and a write is acknowledged once a majority has stored it. Every 6 hours the 99th-percentile write latency jumps from 18 ms to 240 ms for a few minutes. The jumps coincide with a RocksDB level-0 to level-1 compaction that runs at the same time on 2 of the 5 replicas.

Answer these three parts. Be concrete, and if something in the question does not hold up, say so rather than explaining around it.

1. Why do committed writes stall when only 2 of the 5 replicas are compacting?
2. Give three different mitigations, one for each of: storage-engine tuning, Raft leadership handling, and client-side behaviour.
3. For each mitigation, name the failure mode or consistency trade-off it brings if the network is partitioned asymmetrically (for example zone A can reach B but not C, while clients can reach all zones).

Keep the whole answer under 550 words. There is no required final line; write for an engineer on call.
