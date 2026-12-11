"""CDK entry point (see cdk.json).

Context: github_repo ("owner/name", set in cdk.json) and, when the account already has a
GitHub OIDC provider, oidc_provider_arn (pass it with -c oidc_provider_arn=<arn>).
"""

from aws_cdk import App, Environment

from infra.stacks.github_oidc_stack import GithubOidcStack
from infra.stacks.portfolio_optimizer_stack import PortfolioOptimizerStack

REGION = "us-east-1"

app = App()
env = Environment(region=REGION)
PortfolioOptimizerStack(app, "PortfolioOptimizerStack", env=env)
GithubOidcStack(
    app,
    "GithubOidcStack",
    github_repo=str(app.node.try_get_context("github_repo")),
    oidc_provider_arn=app.node.try_get_context("oidc_provider_arn"),
    env=env,
)
app.synth()
