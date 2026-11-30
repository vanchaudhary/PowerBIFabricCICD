# GitHub Deployment Template for Microsoft Fabric

A single approach: **GitHub Actions deploys version-controlled Fabric artifacts
directly to DEV, TEST, and PROD workspaces.**

Includes a small Power BI report/model for your first demo. Notebooks,
DataPipelines, Lakehouses, and other library-supported items can be added later.
There are no Azure DevOps or workspace-to-workspace deployment-pipeline scripts.

## Start here

Read the [setup and first-demo guide](docs/SETUP.md). It explains:

1. How to obtain this template without copying unrelated branches.
2. How to create the service principal and grant Fabric access.
3. What to configure in GitHub and each workspace.
4. How to deploy the sample to DEV, then promote to TEST and PROD.
5. What to maintain when adding your own artifacts.

**Template branch:** `github-deployment-template`.
When downloading a ZIP, select this branch first.
When forking, include this branch and make it your starting point;
do not use the source repository's older `main` contents.

## How it works

```text
Edit and save artifact definitions
  -> Push a feature branch
  -> Review and merge into dev
  -> GitHub Actions checks and publishes to DEV
  -> Promote through PRs: dev -> test -> main
```

| Branch | GitHub Environment | Target |
|---|---|---|
| `dev` | `DEV` | Development workspace |
| `test` | `TEST` | Test workspace |
| `main` | `PROD` | Production workspace |

The branch selects the environment; that environment supplies credentials
and the target workspace ID.

## Only the files you need

| File/folder | Purpose |
|---|---|
| [GitHub workflow](.github/workflows/deploy-fabric.yml) | Runs on pushes to `dev`, `test`, and `main` |
| [Deployment script](.deploy/fabric_workspace.py) | Authenticates and publishes repository artifacts |
| [Template tests](.deploy/test_fabric_workspace.py) | Offline configuration and deletion-safety checks |
| [Parameter examples](parameter.yml) | Optional commented environment-binding examples |
| [Requirements](requirements.txt) | Pinned Python dependencies |
| [Setup guide](docs/SETUP.md) | End-to-end setup, demo, maintenance, and troubleshooting |
| [Sample project](My%20new%20report.pbip) | Open in Power BI Desktop for the first demo |
| [Report definitions](My%20new%20report.Report) / [model definitions](My%20new%20report.SemanticModel) | Optional sample artifacts deployed by the workflow |
| [Git ignore rules](.gitignore) / [licence](LICENSE) | Local-file exclusions and MIT licence |

## Required GitHub environment secrets

Add these to **each** of `DEV`, `TEST`, and `PROD`:

```text
AZURE_CLIENT_ID
AZURE_CLIENT_SECRET
AZURE_TENANT_ID
FABRIC_WORKSPACE_ID
```

Optional GitHub variables:

- `FABRIC_ITEM_TYPES`: unset means all types supported by the pinned library.
- `FABRIC_REPOSITORY_DIRECTORY`: unset means the repository root.
- `FABRIC_DELETE_ORPHANS`: unset means `false`; no automatic deletion.

Adding notebooks, pipelines, or Lakehouses does not require universal extra
environment variables. Adapt the [parameter examples](parameter.yml) for their
actual dependencies and configure external connections securely in Fabric.

## Important boundaries

- The default all-types scope requires assigned Fabric capacity.
- Only artifacts present in Git are published; absent types need no placeholders.
- Deployment does not run notebooks/pipelines, refresh models, or copy Lakehouse data.
- Approval gates must be configured in GitHub; the YAML alone does not enable them.
- Existing target items absent from Git are preserved unless you explicitly enable cleanup.
- Remove the sample project/report/model through a reviewed change when replacing it.

For offline checks after installing the pinned requirements:

```text
python -B -m unittest discover -s .deploy -p "test_*.py"
```

See the [setup guide](docs/SETUP.md) before pushing to deployment branches.
