## Review of Bench Performance
- Temp: 0.2 ~ 0.4 
- Top-P: Doesnt have much affect
- Thinking Budget: 2048 ~ 4096 (smaller was higher)

## Review of Bench Timing Budget
- **Important:** `All tasks have to finish within the 12hr Cap or the whole submission will error.`
- Per-task wall clock time of 8mins with early exit and 28 tools finished within 12hrs
- My split of of 7mins per task

## Strong public bundles

| Author | Public LB | Bundle |
| :---: | :---: | :---: |
| verracodeguacas, Budget-Fit Single Agent | 0.18 | single agent, 8 min / 28 calls / 240 s, prompt says edit by call 12, graph tools unused |
| honghanhhh "LB 0.24" | 0.24 | budget-fit settings + graph tools unregistered + contract-first prompt |
 