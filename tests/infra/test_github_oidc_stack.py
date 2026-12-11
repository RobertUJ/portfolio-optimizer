import json

from aws_cdk import App, Environment
from aws_cdk.assertions import Template

from infra.stacks.github_oidc_stack import GithubOidcStack


def synth(oidc_provider_arn: str | None = None) -> Template:
    stack = GithubOidcStack(
        App(),
        "Test",
        github_repo="acme/demo",
        oidc_provider_arn=oidc_provider_arn,
        env=Environment(region="us-east-1"),
    )
    return Template.from_stack(stack)


def test_role_trusts_only_the_main_branch_of_the_repository() -> None:
    rendered = json.dumps(synth().find_resources("AWS::IAM::Role"))
    assert "repo:acme/demo:ref:refs/heads/main" in rendered
    assert "sts.amazonaws.com" in rendered
    assert "repo:acme/demo:*" not in rendered


def test_role_can_only_assume_the_cdk_bootstrap_roles() -> None:
    rendered = json.dumps(synth().to_json())
    assert "sts:AssumeRole" in rendered
    assert ":role/cdk-*" in rendered


def test_deploy_role_arn_is_exported() -> None:
    synth().has_output("DeployRoleArn", {})


def provider_resources(template: Template) -> list[str]:
    types = [resource["Type"] for resource in template.to_json()["Resources"].values()]
    return [kind for kind in types if "OIDC" in kind or "OpenIdConnect" in kind]


def test_provider_is_created_by_default() -> None:
    assert len(provider_resources(synth())) == 1


def test_an_existing_provider_is_imported_instead_of_created() -> None:
    arn = "arn:aws:iam::123456789012:oidc-provider/token.actions.githubusercontent.com"
    imported = synth(arn)
    assert provider_resources(imported) == []
    assert arn in json.dumps(imported.to_json())
