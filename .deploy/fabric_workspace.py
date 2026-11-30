"""
Fabric CI/CD Deployment Script
===============================
Deploys repository artifacts to a target workspace using fabric-cicd.
By default, all library-supported item types are in scope; absent types do
not need placeholder artifacts. Orphan deletion is disabled by default.

Usage (from repo root):
    python .deploy/fabric_workspace.py

The script determines workspace_id and environment from either:
  1. CLI arguments (run with --help for the full list)
  2. Environment variables (see docs/SETUP.md)

Artifact-specific bindings belong in parameter.yml or Fabric connections,
not in a universal set of notebook/pipeline/lakehouse environment variables.

Docs:
  - fabric-cicd:  https://microsoft.github.io/fabric-cicd/latest/
  - Auth:         https://microsoft.github.io/fabric-cicd/latest/example/authentication/
  - Params:       https://microsoft.github.io/fabric-cicd/latest/how_to/parameterization/
"""

import argparse
import os
from pathlib import Path

from azure.identity import ClientSecretCredential, DefaultAzureCredential
from fabric_cicd import FabricWorkspace, publish_all_items, unpublish_all_orphan_items
from fabric_cicd.constants import ACCEPTED_ITEM_TYPES


def main(argv=None):
    parser = argparse.ArgumentParser(description="Deploy Fabric workspace items with fabric-cicd")
    parser.add_argument("--workspace_id", type=str, default=os.environ.get("FABRIC_WORKSPACE_ID"))
    parser.add_argument("--environment", type=str, default=os.environ.get("ENVIRONMENT"))
    parser.add_argument("--tenant_id", type=str, default=os.environ.get("AZURE_TENANT_ID"))
    parser.add_argument("--client_id", type=str, default=os.environ.get("AZURE_CLIENT_ID"))
    parser.add_argument("--client_secret", type=str, default=os.environ.get("AZURE_CLIENT_SECRET"))
    parser.add_argument(
        "--item_types",
        default=os.environ.get("FABRIC_ITEM_TYPES") or None,
        help="Comma-separated, case-sensitive item types. Default: all library-supported types.",
    )
    parser.add_argument(
        "--repository_directory",
        default=os.environ.get("FABRIC_REPOSITORY_DIRECTORY") or str(Path(__file__).resolve().parent.parent),
        help="Artifact directory containing parameter.yml, if used. Default: repository root.",
    )
    delete_orphans = os.environ.get("FABRIC_DELETE_ORPHANS", "false").strip().lower() or "false"
    if delete_orphans not in ("true", "false"):
        parser.error("FABRIC_DELETE_ORPHANS must be true or false")
    parser.add_argument(
        "--delete_orphans",
        action=argparse.BooleanOptionalAction,
        default=delete_orphans == "true",
        help="Delete target items absent from the repository within the configured scope. Default: disabled.",
    )
    args = parser.parse_args(argv)

    # --- Validate required inputs -------------------------------------------
    if not args.workspace_id:
        parser.error("workspace_id is required (--workspace_id or FABRIC_WORKSPACE_ID env var)")
    if not args.environment:
        parser.error("environment is required (--environment or ENVIRONMENT env var)")

    repository_directory = Path(args.repository_directory).resolve()
    if not repository_directory.is_dir():
        parser.error(f"repository_directory does not exist: {repository_directory}")
    item_type_in_scope = None
    if args.item_types is not None:
        item_type_in_scope = [value.strip() for value in args.item_types.split(",")]
        if any(not value for value in item_type_in_scope):
            parser.error("item_types must be a comma-separated list without empty entries")
        unsupported_types = set(item_type_in_scope) - set(ACCEPTED_ITEM_TYPES)
        if unsupported_types:
            parser.error(f"Unsupported item types: {', '.join(sorted(unsupported_types))}")

    credentials = (args.client_id, args.client_secret, args.tenant_id)
    if any(credentials) and not all(credentials):
        parser.error("Provide all three service-principal credentials, or none to use DefaultAzureCredential")

    # --- Authentication ------------------------------------------------------
    # If SPN credentials are provided, use explicit ClientSecretCredential.
    # Otherwise, fall back to DefaultAzureCredential (works with az login,
    # or an explicitly configured local/runner identity).
    if all(credentials):
        token_credential = ClientSecretCredential(
            client_id=args.client_id,
            client_secret=args.client_secret,
            tenant_id=args.tenant_id,
        )
    else:
        token_credential = DefaultAzureCredential()

    # --- Build FabricWorkspace -----------------------------------------------
    ws_kwargs = {
        "workspace_id": args.workspace_id,
        "environment": args.environment,
        "repository_directory": str(repository_directory),
        "item_type_in_scope": item_type_in_scope,
        "token_credential": token_credential,
    }

    print(f"Deploying to workspace {args.workspace_id} (environment={args.environment})")
    print(f"Repository directory: {repository_directory}")
    print(f"Items in scope: {item_type_in_scope if item_type_in_scope is not None else 'all supported types'}")

    target_workspace = FabricWorkspace(**ws_kwargs)

    # --- Deploy --------------------------------------------------------------
    publish_all_items(target_workspace)
    if args.delete_orphans:
        print("WARNING: Deleting orphan items within the configured scope.")
        unpublish_all_orphan_items(target_workspace)
    else:
        print("Orphan deletion disabled; existing target items are preserved.")
    print("Deployment complete.")


if __name__ == "__main__":
    main()
