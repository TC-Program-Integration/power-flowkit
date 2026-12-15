"""Secure HTTP: the token comes from an environment variable, and inputs and outputs are hidden in run history."""

from flowkit import EnvironmentVariable, Flow, chain, http, manual_trigger

API_TOKEN = EnvironmentVariable("contoso_ApiToken", "API token", description="Token for the example service.")

flow = Flow(
    name="Secure HTTP call",
    key="SecureHttpCall",
    description="Calls a service with a token that is never written into the flow.",
    trigger=manual_trigger(),
    environment_variables=[API_TOKEN],
    actions=chain(
        {
            "Call_service": http(
                "GET",
                "https://api.example.com/items",
                headers={"Authorization": f"Bearer @{{parameters('{API_TOKEN.parameter_name}')}}"},
                runtimeConfiguration={"secureData": {"properties": ["inputs", "outputs"]}},
            )
        }
    ),
)
