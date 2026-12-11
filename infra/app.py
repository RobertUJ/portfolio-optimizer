"""CDK entry point (see cdk.json)."""

from aws_cdk import App, Environment

from infra.stacks.portfolio_optimizer_stack import PortfolioOptimizerStack

REGION = "us-east-1"

app = App()
PortfolioOptimizerStack(app, "PortfolioOptimizerStack", env=Environment(region=REGION))
app.synth()
