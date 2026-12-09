"""Юніт-економіка AI-фічі. Вхідні дані з умови кейсу; ставки розробника і часові припущення позначені."""
REV_AFTER = 9.99 * (1 - 0.15)       # 8.4915 з платежу
OTHER_VAR = 0.90                    # інші змінні витрати без AI, $/міс
BASE = 5223                         # модельна база платних
CUR_AI = 0.06                       # поточні AI Insights, $/міс
LIFE_AFTER = 4                      # місяців після першого продовження
EXPOSURE = 5                        # 1 місяць до рішення + 4 після (витрати AI)
LITE_IN, LITE_OUT = 0.35, 1.50      # $ за 1 млн токенів
DEV_RATE, BUILD_H, AMORT_M, SUPPORT_H = 40, 240, 12, 10   # ASSUMPTION: ставка mid-рівня в Україні, години, амортизація


def call_cost(tokens_in: int, tokens_out: int, price_in: float = LITE_IN, price_out: float = LITE_OUT) -> float:
    return tokens_in * price_in / 1e6 + tokens_out * price_out / 1e6


def fixed_per_month() -> float:
    return BUILD_H * DEV_RATE / AMORT_M + SUPPORT_H * DEV_RATE


def breakeven_pp(ai_per_user: float, fixed_month: float = None) -> float:
    fixed_month = fixed_per_month() if fixed_month is None else fixed_month
    gain = LIFE_AFTER * (REV_AFTER - OTHER_VAR)
    return EXPOSURE * (ai_per_user + fixed_month / BASE) / gain * 100


if __name__ == "__main__":
    feature_worst = 30 * call_cost(1500, 200)
    print(f"Фіча (30 викликів): ${feature_worst:.4f}/платного/міс, фіксовані ${fixed_per_month():.0f}/міс")
    print(f"Окупність: +{breakeven_pp(feature_worst):.2f} п.п. renewal")
    print(f"Daily AI Coach Lite: +{breakeven_pp(30 * call_cost(12000, 600)):.2f} п.п.")
    print(f"Daily AI Coach Pro: +{breakeven_pp(30 * call_cost(12000, 600, 3.0, 15.0)):.2f} п.п.")
