import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import fabric_workspace as deployment
from fabric_cicd import FabricWorkspace
from fabric_cicd._items._base_publisher import ItemPublisher


class DeploymentTemplateTests(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(os.environ, {}, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.arguments = [
            "--workspace_id", str(uuid4()),
            "--environment", "DEV",
        ]

    def test_default_scope_and_authentication_preserve_target_items(self):
        with (
            patch.object(deployment, "FabricWorkspace") as workspace,
            patch.object(deployment, "DefaultAzureCredential") as credential,
            patch.object(deployment, "publish_all_items") as publish,
            patch.object(deployment, "unpublish_all_orphan_items") as delete,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            deployment.main(self.arguments)
        self.assertIsNone(workspace.call_args.kwargs["item_type_in_scope"])
        self.assertIs(workspace.call_args.kwargs["token_credential"], credential.return_value)
        publish.assert_called_once_with(workspace.return_value)
        delete.assert_not_called()

    def test_environment_scope_directory_and_credentials_with_cli_override(self):
        with tempfile.TemporaryDirectory() as directory:
            os.environ.update({
                "FABRIC_ITEM_TYPES": "Report",
                "FABRIC_REPOSITORY_DIRECTORY": directory,
                "AZURE_TENANT_ID": "tenant",
                "AZURE_CLIENT_ID": "client",
                "AZURE_CLIENT_SECRET": "secret",
            })
            with (
                patch.object(deployment, "FabricWorkspace") as workspace,
                patch.object(deployment, "ClientSecretCredential") as credential,
                patch.object(deployment, "publish_all_items"),
                patch.object(deployment, "unpublish_all_orphan_items") as delete,
                contextlib.redirect_stdout(io.StringIO()),
            ):
                deployment.main(self.arguments)
                self.assertEqual(workspace.call_args.kwargs["item_type_in_scope"], ["Report"])
                deployment.main(self.arguments + ["--item_types", "Notebook, DataPipeline,Lakehouse"])
            self.assertEqual(
                workspace.call_args.kwargs["item_type_in_scope"],
                ["Notebook", "DataPipeline", "Lakehouse"],
            )
            self.assertEqual(workspace.call_args.kwargs["repository_directory"], str(Path(directory).resolve()))
            credential.assert_called_with(client_id="client", client_secret="secret", tenant_id="tenant")
            delete.assert_not_called()

    def test_orphan_deletion_requires_opt_in_and_can_be_overridden(self):
        for environment_value, flags, expected in [
            ("", [], False),
            ("false", ["--delete_orphans"], True),
            ("true", [], True),
            ("true", ["--no-delete_orphans"], False),
        ]:
            with self.subTest(environment_value=environment_value, flags=flags):
                os.environ["FABRIC_DELETE_ORPHANS"] = environment_value
                with (
                    patch.object(deployment, "FabricWorkspace") as workspace,
                    patch.object(deployment, "DefaultAzureCredential"),
                    patch.object(deployment, "publish_all_items") as publish,
                    patch.object(deployment, "unpublish_all_orphan_items") as delete,
                    contextlib.redirect_stdout(io.StringIO()),
                ):
                    deployment.main(self.arguments + flags)
                publish.assert_called_once_with(workspace.return_value)
                self.assertEqual(delete.called, expected)

    def test_invalid_configuration_fails_before_deployment(self):
        cases = [
            ({}, ["--workspace_id", ""]),
            ({}, ["--environment", ""]),
            ({}, ["--item_types", "Notebook,,Report"]),
            ({}, ["--item_types", "Notebok"]),
            ({}, ["--item_types", ""]),
            ({"AZURE_CLIENT_ID": "client"}, []),
            ({"FABRIC_DELETE_ORPHANS": "yes"}, []),
            ({}, ["--repository_directory", str(Path(tempfile.gettempdir()) / str(uuid4()))]),
        ]
        for environment, flags in cases:
            with self.subTest(environment=environment, flags=flags):
                with (
                    patch.dict(os.environ, environment, clear=True),
                    patch.object(deployment, "FabricWorkspace") as workspace,
                    patch.object(deployment, "publish_all_items") as publish,
                    contextlib.redirect_stderr(io.StringIO()),
                ):
                    with self.assertRaises(SystemExit) as error:
                        deployment.main(self.arguments + flags)
                self.assertEqual(error.exception.code, 2)
                workspace.assert_not_called()
                publish.assert_not_called()

    def test_publish_failure_does_not_delete_or_report_success(self):
        output = io.StringIO()
        with (
            patch.object(deployment, "FabricWorkspace"),
            patch.object(deployment, "DefaultAzureCredential"),
            patch.object(deployment, "publish_all_items", side_effect=RuntimeError("publish failed")),
            patch.object(deployment, "unpublish_all_orphan_items") as delete,
            contextlib.redirect_stdout(output),
        ):
            with self.assertRaisesRegex(RuntimeError, "publish failed"):
                deployment.main(self.arguments + ["--delete_orphans"])
        delete.assert_not_called()
        self.assertNotIn("Deployment complete.", output.getvalue())

    def test_library_discovers_present_artifacts_without_requiring_absent_types(self):
        for types in (["Report", "SemanticModel"], ["Notebook", "DataPipeline", "Lakehouse"]):
            with self.subTest(types=types), tempfile.TemporaryDirectory() as directory:
                (Path(directory) / "parameter.yml").write_text("find_replace: []\n", encoding="utf-8")
                for item_type in types:
                    artifact = Path(directory) / f"Sample.{item_type}"
                    artifact.mkdir()
                    (artifact / ".platform").write_text(json.dumps({
                        "metadata": {"type": item_type, "displayName": "Sample"},
                        "config": {"logicalId": str(uuid4())},
                    }), encoding="utf-8")
                with (
                    patch("fabric_cicd.fabric_workspace.FabricEndpoint"),
                    patch.object(deployment, "publish_all_items") as publish,
                    patch.object(deployment, "unpublish_all_orphan_items") as delete,
                    contextlib.redirect_stdout(io.StringIO()),
                ):
                    deployment.main(self.arguments + ["--repository_directory", directory])
                workspace = publish.call_args.args[0]
                self.assertIsInstance(workspace, FabricWorkspace)
                workspace._refresh_repository_items()
                self.assertEqual(set(workspace.repository_items), set(types))
                self.assertTrue(set(types).issubset(workspace.item_type_in_scope))
                self.assertEqual(
                    {item_type.value for _, item_type in ItemPublisher.get_item_types_to_publish(workspace)},
                    set(types),
                )
                delete.assert_not_called()


if __name__ == "__main__":
    unittest.main()
