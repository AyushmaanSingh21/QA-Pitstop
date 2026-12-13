from urllib.parse import urlsplit

from .contracts import Check, Role, Suite
from .dsl import describe, describe_assertion


def make_plan(suite: Suite) -> list[Check]:
    path = urlsplit(suite.url).path or "/"
    common = [f"Open {path} in a new browser context."]

    def check(
        key: str, role: Role, title: str, expected: str, step: str, **kwargs
    ) -> Check:
        return Check(
            id=key,
            owner=role,
            title=title,
            expected=expected,
            path=path,
            steps=[*common, step],
            **kwargs,
        )

    plan = [
        check(
            "document",
            "wrench",
            "Document response",
            "A successful HTML document loads.",
            "Observe the entry document response.",
        )
    ]
    if suite.action:
        a = suite.action
        plan.append(
            check(
                "action",
                "wrench",
                f"Activate {a.button}",
                f"The heading “{a.heading}” appears within 2 seconds.",
                f"Click the declared in-page button “{a.button}”.",
                severity="High",
            )
        )
    if rule := suite.product_oracle:
        plan.append(check("subtotal-v1", "wrench", "Subtotal consistency",
                          f"{rule.requirement} (subtotal = unit price × quantity)",
                          f"Read visible values from {rule.unit_price}, {rule.quantity} and {rule.subtotal}."))
    for oracle in suite.proposed:
        from .agents.crew import oracle_check
        plan.append(oracle_check(oracle, path, oracle.id.split("-", 1)[0] if oracle.id.split("-", 1)[0] in
                                 ("wrench", "scout", "polish", "locksmith") else "wrench"))
    for oracle in suite.oracles:
        plan.append(Check(
            id=f"oracle-{oracle.id}", owner="wrench", title=oracle.title, path=path,
            expected=f"{oracle.requirement} [{oracle.source.replace('_', ' ')}, oracle v{oracle.version}]",
            steps=[*common, *map(describe, oracle.steps), *map(describe_assertion, oracle.assertions)],
            severity=oracle.severity, stateful=oracle.mutates))
    if suite.catalogue == "full":
        from .catalogue import plan_items, to_check
        # The catalogue's multi-page layout and full axe checks replace the basic ones.
        plan += [to_check(item, path) for item in plan_items(suite, suite.use_project)]
        for index, journey in enumerate(suite.journeys):
            plan.append(check(f"journey-{index}", "scout", f"{journey.persona} journey",
                              f"Reach {journey.path} and see the heading “{journey.heading}” within 2 seconds.",
                              f"Follow the declared link “{journey.link}”."))
        return [check for check in plan if check.owner in suite.mechanics]
    for width in (1440, 375):
        plan.append(
            check(
                f"layout-{width}",
                "polish",
                f"Layout at {width}px",
                "Document width fits the viewport within 1 CSS pixel.",
                f"Load at {width}px and measure the root scroll width.",
            )
        )
    plan.append(
        check(
            "image-alt",
            "polish",
            "Image text alternatives",
            "Images pass the axe-core image-alt rule.",
            "Run the pinned axe-core image-alt audit.",
        )
    )
    for index, journey in enumerate(suite.journeys):
        plan.append(
            check(
                f"journey-{index}",
                "scout",
                f"{journey.persona} journey",
                f"Reach {journey.path} and see the heading “{journey.heading}” within 2 seconds.",
                f"Follow the declared link “{journey.link}”.",
            )
        )
    return [check for check in plan if check.owner in suite.mechanics]
