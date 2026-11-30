# GitHub-Only Fabric CI/CD: Setup and First Demo

**Goal:** Edit the included report, review it in GitHub, and automatically
deploy it to DEV. Then promote the same release to TEST and PROD.

This guide uses only [the GitHub workflow](../.github/workflows/deploy-fabric.yml)
and [the Python publishing script](../.deploy/fabric_workspace.py).
There is no other deployment approach to configure.

## 1. Understand the basics

| Term | Simple meaning |
|---|---|
| Repository | Version-controlled files in GitHub |
| Branch | A version of those files, such as `dev` or `main` |
| Pull request (PR) | A request to review and merge changes |
| GitHub Actions | Automation that runs when a watched branch changes |
| Service principal | An application identity that signs in without a person |
| Client secret | The password-like credential for that identity |
| Fabric workspace | A container for reports, models, notebooks, and other items |
| Semantic model | Tables, relationships, and calculations used by a report |
| Notebook | Code that processes data |
| Lakehouse | Analytical files and tables stored in OneLake |
| Fabric DataPipeline | Tasks that move data and run processing |

GitHub Actions **deploys definitions**. A Fabric DataPipeline **processes data**.
They are different things.

```text
Feature change -> PR into dev -> GitHub checks and deployment -> DEV workspace
                                |
                       PR: dev -> test -> TEST workspace
                                |
                       PR: test -> main -> PROD workspace
```

## 2. Get only this template

Use the **`github-deployment-template` branch**, not the source repository's
older `main` branch.

### Option A: download a ZIP into a new repository (simplest)

1. Select `github-deployment-template` in the source repository's branch picker.
2. Choose **Code -> Download ZIP** and extract it.
3. Create an empty company-approved GitHub repository.
4. Open the extracted project in VS Code and initialize Git with the initial
   branch named `github-deployment-template`.
5. Review/stage the template files and publish that branch to your new repository.
   Make it the default branch during setup.

The initial template branch does not trigger deployment.
Do not include credentials or unrelated local files when publishing.

### Option B: fork the existing repository

1. Fork it with **Copy the main branch only** turned off so this template branch
   is included.
2. In your fork, set `github-deployment-template` as the default branch.
3. Keep deployment workflows disabled during preparation.
4. Existing `dev`, `test`, or `main` branches may contain the older mixed setup.
   Bring each up to date through a PR from `github-deployment-template`,
   including removal of the obsolete files, before enabling deployments.
5. If a deployment branch does not exist, create it from the template after setup.

Forking can copy other branches/history; the GitHub-only contents are on this
template branch. Use the ZIP option if you want a fresh repository with no old history.

## 3. Arrange access

Ask the right people for:

| Person | Needed work |
|---|---|
| Entra app administrator | Create an app registration/credential |
| Fabric tenant administrator | Allow the application to call Fabric APIs |
| Workspace/capacity administrator | Prepare DEV/TEST/PROD, capacity, and access |
| GitHub repository administrator | Configure Actions, environments, secrets, and reviewers |
| Report/data developer | Save artifact definitions and verify the result |

For the first demo you need:

- A suitable Power BI/Fabric user licence for authoring and viewing.
- Power BI Desktop supporting the included project format.
- Three normal Fabric workspaces, ideally dedicated to this project.
- Assigned, available Fabric capacity for the default all-types scope.
- GitHub Actions/runner access permitted by your company.

The script does not create workspaces, purchase capacity, or provision databases.
Azure subscription Contributor access does not grant Fabric workspace access.

## 4. Create the service principal

1. Open [Azure Portal](https://portal.azure.com) in the directory containing Fabric.
2. Open **Microsoft Entra ID -> App registrations -> New registration**.
3. Name it, for example, `Fabric-GitHub-CICD`.
4. Choose the single-tenant account option and register it.
   A redirect URI is not needed for this client-secret flow.
5. Copy **Application (client) ID** and **Directory (tenant) ID**.
6. Open **Certificates & secrets -> New client secret**.
7. Choose an expiry following company policy.
8. Copy the secret **Value**, not the Secret ID. It is displayed only once.

Store it securely and plan rotation before expiry.
Never commit it in code, `.env`, this guide, or screenshots.
An app registration alone has no Fabric access; complete the next step.
Do not add broad Graph permissions or Azure roles just to troubleshoot this flow.

## 5. Configure Fabric and the workspaces

### Tenant administrator

Confirm the setting **Service principals can call Fabric public APIs**
(also called **Service principals can use Fabric APIs** in some documentation).
Use an approved Entra security group containing this service principal.
See [official tenant-setting instructions](https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-developer).

This template uses existing workspaces. The separate setting permitting
service principals to create workspaces/connections is not needed unless you
add provisioning automation.

### Workspace administrator

For each of DEV, TEST, and PROD:

1. Create a normal workspace, such as `Sales-DEV`. Do not use My workspace.
2. Assign suitable capacity and confirm it is available, not paused.
3. Open **Manage access -> Add people or groups**.
4. Add the service principal or its approved group with **Member** access.
5. Give developers/testers the access needed to verify results.
6. Copy the workspace GUID from:
   `https://app.fabric.microsoft.com/groups/<workspace-guid>/...`.

Use the **workspace GUID**, not its name, a report ID, capacity ID, or full URL.
Keep the three targets distinct. API/identity support varies by item feature;
validate the actual artifacts you will deploy.

## 6. Configure GitHub

### Environments and secrets

Under repository **Settings -> Environments**, create `DEV`, `TEST`, and `PROD`.
Add these secrets to **each** environment:

| Secret | Value |
|---|---|
| `AZURE_CLIENT_ID` | Application client ID |
| `AZURE_TENANT_ID` | Directory tenant ID |
| `AZURE_CLIENT_SECRET` | Client secret **Value** |
| `FABRIC_WORKSPACE_ID` | This environment's workspace GUID |

For a demo the application credentials can be the same in all three, but the
workspace GUIDs must select the correct target. Secrets are not copied between
environments automatically. A separate production identity can be used if required.

Do not add an `ENVIRONMENT` secret: the workflow derives it from the branch.
It does not read your laptop's `.env` file.

### Optional variables

Leave these unset for the first demo:

| GitHub variable | Default | Use |
|---|---|---|
| `FABRIC_ITEM_TYPES` | All types supported by the pinned library | Optional case-sensitive type filter, e.g. `SemanticModel,Report` |
| `FABRIC_REPOSITORY_DIRECTORY` | Repository root | Optional artifact directory containing the parameter file too |
| `FABRIC_DELETE_ORPHANS` | `false` | Deliberate deletion of target items missing from Git |

Store them as repository/environment **variables**, not required secrets.
The default all-types scope requires assigned capacity even for the sample.
A narrower Power BI-only scope has different capacity/licensing requirements.

### Branches and approvals

1. Prepare `dev`, `test`, and `main` from the clean template contents.
   If your fork already contains these branches, follow Section 2 first.
2. Protect `test` and `main`: require reviewed PRs and block force pushes.
3. Configure required reviewers for GitHub Environments `TEST` and `PROD`.
4. Restrict deployment branches: DEV allows `dev`, TEST allows `test`,
   PROD allows `main`.
5. Leave DEV without deployment reviewers for quick feedback.
6. Enable the single **Deploy to Fabric Workspace** workflow after secrets,
   permissions, and all target branches are ready.

Creating/pushing a watched branch can trigger deployment. Prepare secrets and
approvals first. Approval/ruleset availability depends on GitHub plan and visibility.
If required gates are unavailable, agree an alternative before production.

## 7. Deploy the sample to DEV

1. Clone/open your prepared repository and start from `dev`.
2. Create a feature branch, for example `feature/first-demo`.
3. Open [My new report.pbip](../My%20new%20report.pbip) in Power BI Desktop.
4. Add a report text box: **GitHub deployment demo version 1**.
5. Save. Close Desktop before switching or merging branches.
6. In VS Code Source Control, review and stage only intended report/model changes.
   Do not stage local caches, secrets, `.env`, or unrelated files.
7. Commit and push the feature branch.
8. In GitHub, create a PR: **base `dev`**, **compare `feature/first-demo`**.
9. Review and merge it.
10. Open **Actions -> Deploy to Fabric Workspace** and inspect the run.

The workflow checks out the branch, installs pinned dependencies, runs offline
template checks, and uses the Python script to publish to DEV.
Pushing only a feature branch does not deploy. No manual **Run workflow**
trigger is configured.

In Fabric:

1. Open DEV and confirm the report/model exist.
2. Refresh the semantic model if needed, especially on first deployment.
3. Open the report and verify the new text and sample data.

The sample uses embedded data. Keep [parameter.yml](../parameter.yml) at
`find_replace: []`; no SQL credentials, gateway, or external connection IDs are needed.
You do not need Desktop's **Publish** button for this promotion.

## 8. Promote to TEST and PROD

| PR | Result after merge |
|---|---|
| `dev -> test` | Deployment to TEST |
| `test -> main` | Deployment to PROD |

If reviewers are configured, the run waits. An approver opens **Actions -> run ->
Review deployments**, selects the environment, and approves.
Verify the content and data after each deployment.

A promotion includes all changes in the source branch; keep unfinished work
on feature branches. Bring production hotfixes back into TEST and DEV through PRs.

## 9. Replace or extend the sample

### Your own reports

Save/export Git-compatible Power BI project definitions. Include required
`.platform` metadata and unique logical IDs.
Remove the optional sample project/report/model through a reviewed change
when you no longer want it deployed.
Since cleanup is disabled, removing it from Git does not remove it from Fabric.
Plan any target removal separately.

### Notebooks, DataPipelines, and Lakehouses

1. Author in a development workspace.
2. Export/commit their supported Git-compatible definitions into the repository.
3. Include dependencies, such as an attached Fabric `Environment`, when needed.
4. Keep the default scope or update your explicit `FABRIC_ITEM_TYPES` variable.
5. Configure connections and environment references.

No Python change is normally needed for another supported artifact.
A standalone `.pbix`, `.pbit`, or `.ipynb` is not a substitute for the required
Fabric item definition.

Fabric Git integration is optional for bringing workspace-authored definitions
into Git. Its source-control authentication is separate from this deployment
identity. Use a dedicated authoring branch/workspace and commit changes back;
avoid competing Git sync and API deployment against the same target.

### Environment-specific bindings

[parameter.yml](../parameter.yml) contains commented examples for:

- Notebook -> target Lakehouse/workspace.
- Pipeline activity -> target notebook/workspace.
- External pipeline connections and Lakehouse shortcut targets.
- Semantic model connections.

Replace all placeholders/sample names, then uncomment only matching entries.
For `find_replace`, comment out `find_replace: []` first. Keep each top-level key
once and preserve indentation.
Use `DEV`, `TEST`, and `PROD` keys matching `ENVIRONMENT`; missing keys can skip replacements.
`$items` resolves a named target artifact; `$workspace` resolves the target workspace.
Named dependencies must be available and in scope when deployed together.

There are no universal additional environment variables merely for adding these
types. External connections, their credentials, gateway requirements, and
deployment/runtime permissions depend on the actual project.
Configure credentials securely in Fabric, not in the parameter file.
This workflow does not automatically expand invented placeholders or `LAKEHOUSE_ID`.

## 10. What you maintain

| File/setting | Maintain |
|---|---|
| [Workflow](../.github/workflows/deploy-fabric.yml) | Branch/environment mapping and any additional automated checks |
| [Python script](../.deploy/fabric_workspace.py) | Shared publishing logic; not edited for each notebook |
| [Parameter file](../parameter.yml) | Actual target bindings and non-secret external IDs |
| [Requirements](../requirements.txt) | Tested library versions, upgraded through reviewed changes |
| [Tests](../.deploy/test_fabric_workspace.py) | Configuration and deletion-safety regression checks |
| Artifact definitions | Report/model/notebook/pipeline changes |
| GitHub secrets/variables | Credential rotation, workspace IDs, optional scope/directory/deletion policy |
| Fabric workspaces/connections | Capacity, access, credentials, and runtime schedules |

When rotating a secret, update every environment using it before expiry and
validate the new credential in DEV.
When moving artifacts, move the parameter file too and set
`FABRIC_REPOSITORY_DIRECTORY`.

The workflow checks configuration **after the deployment-triggering merge**;
it is not a feature-PR validation workflow. It does not provide full application tests.
Run local offline checks after installing the pinned requirements in an isolated environment:

```text
python -B -m unittest discover -s .deploy -p "test_*.py"
```

## 11. Safety and troubleshooting

**Deployment publishes definitions, not runtime results.** It does not refresh
models, run notebooks/pipelines, migrate Lakehouse data, or create external credentials.
Add such automation separately if required; confirm API identity support and
wait for completion, not just a queued request.

**Orphan deletion stays off by default.** Enabling it may remove unrelated target
items within scope and affect their data. Use it only with an agreed ownership/removal policy.

| Problem | Check |
|---|---|
| Nothing runs | Actions enabled, correct branch, current workflow on that branch |
| Authentication fails | Secret Value/expiry, correct tenant, secrets in the resolved environment |
| Access denied | Allowed tenant group and service-principal workspace role |
| Capacity error | Capacity assignment/availability and configured type scope |
| Run waits | Configured environment reviewer must approve |
| Item missing | Definition/metadata committed and type in scope |
| PROD still references DEV | Adapted parameter values/keys, target bindings, and runtime access |
| Report blank | Refresh history and any external credentials/connections |
| Deleted Git item remains | Expected with cleanup disabled |

### Ready checklist

- [ ] Clean template contents on deployment branches.
- [ ] Service principal, tenant setting, and workspace roles configured.
- [ ] Workspaces have suitable available capacity.
- [ ] Four secrets set in every GitHub Environment.
- [ ] Branch restrictions and release approvals understood.
- [ ] Only intended definitions committed; no credentials/local caches.
- [ ] Sample parameters empty, or examples adapted for actual dependencies.
- [ ] DEV report changed and verified before TEST/PROD promotion.

## References

- [Template overview](../README.md)
- [Comment/uncomment parameter examples](../parameter.yml)
- [Fabric identity support](https://learn.microsoft.com/en-us/rest/api/fabric/articles/identity-support)
- [Tenant developer settings](https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-developer)
- [fabric-cicd documentation](https://microsoft.github.io/fabric-cicd/latest/)
