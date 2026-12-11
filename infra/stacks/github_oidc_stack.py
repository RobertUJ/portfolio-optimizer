"""Lets GitHub Actions deploy with short-lived credentials (OIDC) instead of stored AWS keys."""

from typing import Any

from aws_cdk import CfnOutput, Stack
from aws_cdk import aws_iam as iam
from constructs import Construct

GITHUB_OIDC_URL = "https://token.actions.githubusercontent.com"
GITHUB_OIDC_HOST = "token.actions.githubusercontent.com"
AUDIENCE = "sts.amazonaws.com"


class GithubOidcStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        github_repo: str,
        oidc_provider_arn: str | None = None,
        **kwargs: Any,  # noqa: ANN401
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # An account allows one provider per URL: reuse it when it already exists.
        provider = (
            iam.OidcProviderNative.from_oidc_provider_arn(self, "GithubOidc", oidc_provider_arn)
            if oidc_provider_arn
            else iam.OidcProviderNative(
                self, "GithubOidc", url=GITHUB_OIDC_URL, client_ids=[AUDIENCE]
            )
        )

        role = iam.Role(
            self,
            "GithubDeployRole",
            description=f"Deploys {github_repo} from the main branch",
            assumed_by=iam.WebIdentityPrincipal(
                provider.oidc_provider_arn,
                conditions={
                    "StringEquals": {
                        f"{GITHUB_OIDC_HOST}:aud": AUDIENCE,
                        f"{GITHUB_OIDC_HOST}:sub": f"repo:{github_repo}:ref:refs/heads/main",
                    }
                },
            ),
        )
        # cdk deploy only needs to assume the roles that `cdk bootstrap` created.
        role.add_to_policy(
            iam.PolicyStatement(
                actions=["sts:AssumeRole"],
                resources=[f"arn:aws:iam::{self.account}:role/cdk-*"],
            )
        )

        CfnOutput(self, "DeployRoleArn", value=role.role_arn)
