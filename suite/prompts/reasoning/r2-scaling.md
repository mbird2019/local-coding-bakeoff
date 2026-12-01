A nightly data-processing job is run on N identical workers. The team measured:

- with 8 workers the job takes 95 minutes,
- with 16 workers the job takes 71 minutes.

Assume the run time follows T(N) = F + W / N, where F is a part that does not shrink with more workers (for example start-up and one final merge step) and W is the parallel work measured in worker-minutes.

The operations lead says: "Going from 16 to 32 workers will bring it down to about 48 minutes, because each doubling cut the time before, so we just pay for double the machines."

1. Work out F and W from the two measurements.
2. Predict the run time with 32 workers and with 4 workers.
3. Is the operations lead right? Say what the model predicts for 32 workers and the lowest run time any number of workers could reach.
4. Two cheaper ideas are on the table: (a) leave the worker count alone and shorten the merge step that makes up most of F, by half; (b) go to 32 workers. Compare them using your model, and say what you would do first and what extra measurement would tell you whether the model itself is right.

Keep the answer under 450 words. Show the arithmetic.
