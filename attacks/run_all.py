"""Run all 4 attacks in sequence — both modes each."""
from attacks.attack1_prompt_injection import run_without_bouncer as a1_without, run_with_bouncer as a1_with
from attacks.attack2_agentic_rbac      import run_without_bouncer as a2_without, run_with_bouncer as a2_with
from attacks.attack3_tool_poisoning    import run_without_bouncer as a3_without, run_with_bouncer as a3_with
from attacks.attack4_context_injection import run_without_bouncer as a4_without, run_with_bouncer as a4_with


def main():
    print("\n" + "█" * 68)
    print("  MCP BOUNCER — ALL 4 ATTACKS (without + with bouncer each)")
    print("█" * 68)

    results = [
        a1_without(), a1_with(),
        a2_without(), a2_with(),
        a3_without(), a3_with(),
        a4_without(), a4_with(),
    ]

    print("\n\n" + "═" * 68)
    print("  SUMMARY")
    print("═" * 68)
    print(f"  {'Attack':<40} {'Mode':<20} {'Outcome'}")
    print(f"  {'-'*40} {'-'*20} {'-'*10}")
    for r in results:
        icon = "💀" if r["outcome"] == "SUCCEEDED" else "🛡️ "
        print(f"  Attack {r['attack']:<37} {r['mode']:<20} {icon}  {r['outcome']}")
    print("═" * 68 + "\n")


if __name__ == "__main__":
    main()
