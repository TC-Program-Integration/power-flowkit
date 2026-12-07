"""Tests for environment variables: the flow's parameter, its expressions, and the solution files."""

import tempfile
import unittest
import zipfile
from pathlib import Path

from flowkit import EnvironmentVariable, Flow, chain, check, compose, http_request_trigger
from tests.helpers import get, solution

MAILBOX = EnvironmentVariable(
    "test_SharedMailbox", "Shared mailbox", default="ops@example.com", description="Sender of alerts"
)
MAILBOX_PARAMETER = "Shared mailbox (test_SharedMailbox)"
DEFINITION = "environmentvariabledefinitions/test_SharedMailbox/environmentvariabledefinition.xml"


def flow_using(*variables: EnvironmentVariable, key: str = "UseMailbox") -> Flow:
    """A flow with one Compose per variable, each reading that variable."""
    actions = chain({f"Read_{v.schema_name}": compose(v.expression) for v in variables})
    return Flow(
        name="Use mailbox",
        key=key,
        trigger=http_request_trigger(),
        actions=actions,
        environment_variables=list(variables),
    )


class ParameterTest(unittest.TestCase):
    """A variable is a parameter of the flow, declared next to $connections."""

    def test_declares_the_parameter(self):
        definition = flow_using(MAILBOX).definition()
        self.assertEqual(
            get(definition, "parameters", MAILBOX_PARAMETER),
            {
                "defaultValue": "ops@example.com",
                "type": "String",
                "metadata": {"schemaName": "test_SharedMailbox", "description": "Sender of alerts"},
            },
        )
        self.assertIn("$connections", get(definition, "parameters"))
        self.assertEqual(check(definition), [])

    def test_expressions(self):
        self.assertEqual(MAILBOX.expression, f"@parameters('{MAILBOX_PARAMETER}')")
        self.assertEqual(MAILBOX.interpolated, f"@{{parameters('{MAILBOX_PARAMETER}')}}")

    def test_types_and_defaults(self):
        number = EnvironmentVariable("test_Limit", "Limit", type="Number")
        boolean = EnvironmentVariable("test_Enabled", "Enabled", type="Boolean", default=True)
        rules = EnvironmentVariable("test_Rules", "Rules", type="JSON", default='{"max": 3}')
        parameters = flow_using(number, boolean, rules).definition()["parameters"]
        self.assertEqual(get(parameters, "Limit (test_Limit)", "type"), "Int")
        self.assertEqual(get(parameters, "Limit (test_Limit)", "defaultValue"), 0)
        self.assertEqual(get(parameters, "Enabled (test_Enabled)", "type"), "Bool")
        self.assertEqual(get(parameters, "Enabled (test_Enabled)", "defaultValue"), True)
        self.assertEqual(get(parameters, "Rules (test_Rules)", "type"), "Object")
        self.assertEqual(get(parameters, "Rules (test_Rules)", "defaultValue"), {"max": 3})

    def test_rejects_bad_declarations(self):
        with self.assertRaisesRegex(ValueError, "not a Number value"):
            EnvironmentVariable("test_Limit", "Limit", type="Number", default="3")
        with self.assertRaisesRegex(ValueError, "not a JSON value"):
            EnvironmentVariable("test_Rules", "Rules", type="JSON", default="{")
        with self.assertRaisesRegex(ValueError, "single quote"):
            EnvironmentVariable("test_Owner", "Bob's mailbox")
        with self.assertRaisesRegex(ValueError, "letters, digits"):
            EnvironmentVariable("test-Mailbox", "Mailbox")

    def test_reference_without_declaration_is_reported(self):
        actions = chain({"Read": compose(MAILBOX.expression)})
        problems = check(Flow(name="T", key="T", trigger=http_request_trigger(), actions=actions).definition())
        self.assertEqual(problems, [f"parameters('{MAILBOX_PARAMETER}'): not declared in the flow's parameters"])


class SolutionFilesTest(unittest.TestCase):
    """The solution carries one definition file and one root component per variable."""

    def build_zip(self, *flows: Flow) -> tuple[list[str], str, str]:
        """Builds the solution of `flows`; returns the zip's names, the definition XML and solution.xml."""
        with tempfile.TemporaryDirectory() as out:
            target = solution(*flows).build(Path(out))
            with zipfile.ZipFile(target) as z:
                names = z.namelist()
                definition = next(
                    (z.read(n).decode() for n in names if n.startswith("environmentvariabledefinitions/")), ""
                )
                manifest = z.read("solution.xml").decode()
        return names, definition, manifest

    def test_zip_holds_definition_and_root_component(self):
        _, definition, manifest = self.build_zip(flow_using(MAILBOX))
        self.assertIn('<environmentvariabledefinition schemaname="test_SharedMailbox">', definition)
        self.assertIn("<defaultvalue>ops@example.com</defaultvalue>", definition)
        self.assertIn("<type>100000000</type>", definition)
        self.assertIn("<isrequired>0</isrequired>", definition)
        self.assertIn('<RootComponent type="380" schemaName="test_SharedMailbox" behavior="0" />', manifest)

    def test_boolean_default_is_yes_or_no(self):
        flag = EnvironmentVariable("test_Enabled", "Enabled", type="Boolean", default=False)
        _, definition, _ = self.build_zip(flow_using(flag))
        self.assertIn("<defaultvalue>no</defaultvalue>", definition)
        self.assertIn("<type>100000002</type>", definition)

    def test_same_declaration_in_two_flows_is_one_definition(self):
        names, _, manifest = self.build_zip(flow_using(MAILBOX, key="A"), flow_using(MAILBOX, key="B"))
        self.assertEqual([n for n in names if n.startswith("environmentvariabledefinitions/")], [DEFINITION])
        self.assertEqual(manifest.count('schemaName="test_SharedMailbox"'), 1)

    def test_conflicting_declarations_raise(self):
        other = EnvironmentVariable("test_SharedMailbox", "Shared mailbox", default="other@example.com")
        with self.assertRaisesRegex(ValueError, "declared twice"):
            solution(flow_using(MAILBOX, key="A"), flow_using(other, key="B")).validate()

    def test_name_needs_the_solution_prefix(self):
        with self.assertRaisesRegex(ValueError, "solution prefix"):
            solution(flow_using(EnvironmentVariable("other_Mailbox", "Mailbox"))).validate()

    def test_french_labels_and_blank_name_check(self):
        """French display name and description emit 1036 labels; blank display_name_fr is rejected."""
        fr_var = EnvironmentVariable(
            "test_Mailbox",
            "Shared mailbox",
            display_name_fr="Boîte partagée",
            description="Sender of alerts",
            description_fr="Expéditeur des alertes",
            default="ops@example.com",
        )
        _, definition, _ = self.build_zip(flow_using(fr_var))
        self.assertIn('<label description="Boîte partagée" languagecode="1036" />', definition)
        self.assertIn('<label description="Expéditeur des alertes" languagecode="1036" />', definition)
        with self.assertRaisesRegex(ValueError, "French display name"):
            EnvironmentVariable("test_Mailbox", "Shared mailbox", display_name_fr="   ")
