"""Parallel branches: two branches start together after one action, and a last action waits for both."""

from flowkit import Flow, chain, compose, manual_trigger, ok, parallel

flow = Flow(
    name="Parallel branches",
    key="ParallelBranches",
    description="Runs two independent steps side by side, then joins them.",
    trigger=manual_trigger(),
    actions=chain(
        {
            "Start": compose("go"),
            **parallel(
                ok("Start"),
                {
                    "Branch_A": compose("first branch"),
                    "Branch_B": compose("second branch"),
                },
            ),
            "Join": compose("both branches done", ok("Branch_A", "Branch_B")),
        }
    ),
)
