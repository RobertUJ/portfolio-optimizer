"""Public service: the container image on Lambda behind a throttled API Gateway HTTP API."""

from pathlib import Path
from typing import Any

from aws_cdk import CfnOutput, Duration, Stack
from aws_cdk import aws_apigatewayv2 as apigwv2
from aws_cdk import aws_ecr_assets as ecr_assets
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk.aws_apigatewayv2_integrations import HttpLambdaIntegration
from constructs import Construct

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


class PortfolioOptimizerStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs: Any) -> None:  # noqa: ANN401
        super().__init__(scope, construct_id, **kwargs)

        function = lambda_.DockerImageFunction(
            self,
            "OptimizerFunction",
            code=lambda_.DockerImageCode.from_image_asset(
                str(REPOSITORY_ROOT), platform=ecr_assets.Platform.LINUX_AMD64
            ),
            architecture=lambda_.Architecture.X86_64,
            memory_size=2048,
            timeout=Duration.seconds(29),  # API Gateway gives up at 30 s
            log_group=logs.LogGroup(self, "OptimizerLogs", retention=logs.RetentionDays.TWO_WEEKS),
        )

        api = apigwv2.HttpApi(
            self,
            "OptimizerApi",
            default_integration=HttpLambdaIntegration("OptimizerIntegration", function),
            create_default_stage=False,
        )
        apigwv2.HttpStage(
            self,
            "DefaultStage",
            http_api=api,
            stage_name="$default",
            auto_deploy=True,
            throttle=apigwv2.ThrottleSettings(rate_limit=5, burst_limit=10),
        )

        CfnOutput(self, "ServiceUrl", value=api.api_endpoint)
