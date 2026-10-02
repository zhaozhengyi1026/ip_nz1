# Prompt-sensitivity clean-checkout audit

Fresh GitHub checkout `4977162f1bdd84c74094980c580d8f4878e8f3f6`,
under workspace `Temp/repro-prompt-sensitivity-4977162`, 2026-10-02.
No private images, labels or selection freezes were copied.

After clone termination with exit0,186 tests ran in4.939s:183 passed,
3 explicit private-input skips,0 failures. Citation check passed22 references,
all cited, none unknown. Git status and tracked hidden-label/annotation queries
were empty. Temporary files and matplotlib cache were assigned to workspace D:.

An earlier check was mistakenly started while clone was still running. It could
not discover tests or locate the citation script/HEAD. That incomplete-checkout
attempt is not counted as a regression test; the same live clone handle was
observed until successful completion, without restarting or altering it.

These public tests do not execute private prompt-exclusion verifiers, prove
semantic isolation or independently reproduce GPU inference. In the original
workspace,1890 frozen rankings and metrics,54 observed comparisons and162
intervals were independently reconstructed using private inputs. The report
contains all18 configurations. Plan§4.2 near-duplicate isolation remains unmet
and disclosed; this retrospective analysis does not repair it.
