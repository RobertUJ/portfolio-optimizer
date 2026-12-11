import pytest
from aws_cdk import App, Environment
from aws_cdk.assertions import Match, Template

from infra.stacks.portfolio_optimizer_stack import PortfolioOptimizerStack


@pytest.fixture(scope="module")
def template() -> Template:
    stack = PortfolioOptimizerStack(App(), "Test", env=Environment(region="us-east-1"))
    return Template.from_stack(stack)


def test_function_is_a_container_image_with_the_agreed_limits(template: Template) -> None:
    template.has_resource_properties(
        "AWS::Lambda::Function",
        {"PackageType": "Image", "MemorySize": 2048, "Timeout": 29, "Architectures": ["x86_64"]},
    )


def test_function_has_no_reserved_concurrency(template: Template) -> None:
    template.has_resource_properties(
        "AWS::Lambda::Function", {"ReservedConcurrentExecutions": Match.absent()}
    )


def test_logs_are_kept_fourteen_days(template: Template) -> None:
    template.has_resource_properties("AWS::Logs::LogGroup", {"RetentionInDays": 14})


def test_every_route_goes_to_the_function(template: Template) -> None:
    template.has_resource_properties("AWS::ApiGatewayV2::Route", {"RouteKey": "$default"})


def test_default_stage_is_throttled(template: Template) -> None:
    template.has_resource_properties(
        "AWS::ApiGatewayV2::Stage",
        {
            "StageName": "$default",
            "DefaultRouteSettings": {"ThrottlingRateLimit": 5, "ThrottlingBurstLimit": 10},
        },
    )


def test_service_url_is_exported(template: Template) -> None:
    template.has_output("ServiceUrl", {})
