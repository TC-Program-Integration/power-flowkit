"""Error handling: try / catch / finally scopes, with the run marked Failed when the attempt failed."""

from flowkit import Flow, chain, compose, http, manual_trigger, terminate_failed, try_catch

flow = Flow(
    name="Sync with error handling",
    key="SyncWithErrorHandling",
    description="Calls a service; when that fails, the catch scope ends the run as Failed with a clear message.",
    trigger=manual_trigger(),
    actions=chain(
        {
            **try_catch(
                "Sync",
                attempt={"Call_service": http("GET", "https://api.example.com/items")},
                handle={
                    "Fail_the_run": terminate_failed("SyncFailed", "The service call failed; see Try_Sync."),
                },
                finally_={"Log_done": compose("Sync finished, whatever happened.")},
            )
        }
    ),
)
