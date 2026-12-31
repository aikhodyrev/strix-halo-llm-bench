# Harness

Requires Python 3 and an OpenAI-compatible endpoint (e.g. llama.cpp or Gufo)
serving the model under test. Set `BENCH_HOST` to the endpoint host, default
`127.0.0.1`.

```bash
# light: 20 scenarios
python3 agent_eval_suite.py light.json "tag:8080"

# hard: 20 multi-step scenarios
python3 hard_dsh_suite.py hard.json "tag:8080"

# tutor (6), diag (3), vision (9); model_suite.py must be in the same folder
python3 model_suite_hard.py --port 8080 --model qwen4-35b --tag tag \
  --suites tutor,diag,vision --out tutor-diag-vision.json

# Russian language leak check
python3 leak_check.py --port 8080 --model qwen4-35b --tag tag

# prompt-based sensitive/task/tools router check (start model on port 8146)
python3 router_test.py
```

`agent_eval_suite.py` and `hard_dsh_suite.py` expect the `LABEL:PORT` second
argument and write the JSON path given as the first argument. The vision
images are synthetic and live in `vision_hard/`.
