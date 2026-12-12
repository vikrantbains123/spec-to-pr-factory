# Setting up the factory workflow

The factory runs in GitHub Actions (`.github/workflows/factory-run.yml`). It needs three things:
an Anthropic API key, a GitHub App that acts as the factory's bot identity, and a `factory` label.

## Why a GitHub App?

Pull requests opened with the built-in `GITHUB_TOKEN` **do not trigger other workflows**.
GitHub does this on purpose to stop workflows from triggering each other in loops. For the factory,
it would mean CI never runs on its PRs, so the required checks would never pass.

A GitHub App gives the factory its own identity (`<app-name>[bot]`) and short-lived tokens.
Its PRs trigger CI like anyone else's, and because the bot is the author, *you* can approve them.

## 1. Create the GitHub App

1. Go to **GitHub → your profile picture → Settings → Developer settings → GitHub Apps → New GitHub App**.
2. **GitHub App name:** something unique, for example `spec-to-pr-factory-<your-username>`.
3. **Homepage URL:** your repository URL.
4. **Webhook:** untick **Active** (the factory doesn't need webhooks).
5. **Repository permissions:**
   - Contents: **Read and write**
   - Issues: **Read and write**
   - Pull requests: **Read and write**
   - (Metadata: Read-only is selected automatically.)
6. **Where can this GitHub App be installed?** Only on this account.
7. Click **Create GitHub App**.
8. On the App's page, copy the **Client ID**.
9. Scroll to **Private keys** and click **Generate a private key**. A `.pem` file downloads.

## 2. Install the App on the repository

On the App's page, click **Install App**, choose your account, select **Only select repositories**,
pick `spec-to-pr-factory`, and click **Install**.

## 3. Add the secrets and variables

Repository **Settings → Secrets and variables → Actions**:

| Kind | Name | Value |
|---|---|---|
| Secret | `ANTHROPIC_API_KEY` | Your Anthropic API key |
| Secret | `FACTORY_APP_PRIVATE_KEY` | The whole contents of the `.pem` file, including the BEGIN/END lines |
| Variable | `FACTORY_APP_CLIENT_ID` | The Client ID from step 1.8 |
| Variable (optional) | `FACTORY_MAX_COST_USD` | Dollar budget per run, default `3.00` |

Then delete the `.pem` file from your computer; GitHub can generate a new one if you ever need it.

## 4. Create the label

**Issues → Labels → New label**, name it `factory`.

## 5. Run it

1. **Issues → New issue → Factory spec.** Fill in the form and submit it.
2. Add the `factory` label.
3. Watch **Actions → Factory run**. The factory comments on the issue when it starts and when the PR is ready.
4. Review the PR, wait for the checks, and merge it if you're happy.

If the checks still fail after the repair rounds, the factory opens the PR as a **draft** marked
"Needs a human", so you can see what it tried.

## Security notes

- Only people with triage access or more can add labels, so only maintainers can start a run.
- The issue body is untrusted. The workflow writes it to a file and never interpolates it into a
  shell command; the PR's branch name is a sanitised slug.
- The App token is limited to contents, issues and pull requests, and expires within an hour.
- The factory never merges. Required checks and your review still apply.
