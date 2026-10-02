# Follow-up sample verification and remote preflight

2026-10-02. Independent verifier uses cosine radius-neighbor search plus
union-find instead of production matrix-edge BFS, and rank/component-key sorting
instead of production round-robin. No production grouping/sampling helper and
no reference labels were used. All hashes, component membership,2600ordered IDs,
all metadata columns and receipt counts matched.

Eligible population:4643images/363prompt groups/362lexical components.
Frozen sample:2500seen+100Dreamina=2600, with100reserved seen pairs.
This verifies the declared lexical/sample rule, not semantic isolation or
unexposed human labels. Original study remains unchanged.

Read-only SSH to SuperPOD succeeded; squeue was empty. The current savail tool
requires `-p normal`; the initial no-argument call returned a usage error, then
the partition-specific retry succeeded with idle/partially-free GPUs. Quota
command reported3.39/160GPU-hours for this user in its displayed October1–2
window; this is that command's report, not a complete billing reconstruction.

The environment is actually at
`/scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508`, not under ip_nz1/envs.
The initial guessed project-relative environment check was false; explicit
directory inspection located the existing environment. Project data directory
exists, but follow-up image coverage and model execution have not been checked.
No files were transferred and no jobs submitted in this preflight.

The [current official quick-start](https://hkust-hpc-docs.readthedocs.io/latest/quick-start/index.html)
was re-read: heavy work belongs in scheduled compute jobs, not login nodes;
GPU requests use proportional memory allocation. It also requests acknowledging
the facilities in resulting work. Manuscript acknowledgement was added; sending
a paper/URL to support is not performed without a finalized/publication workflow.
Availability/quota must be refreshed again immediately before actual submission.

Next prerequisites: freeze source/runtime versions, validate local/remote image
coverage, use rsync for scoped transfers, verify remote hashes, then perform a
small batch smoke before the single declared follow-up. Sample verification
alone is not evidence of runtime readiness.
