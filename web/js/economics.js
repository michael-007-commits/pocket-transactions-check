// Юніт-економіка AI-фічі. Порт pocket_check/economics.py з параметрами, які можна змінювати.
(function (root) {
  const DEFAULTS = {
    price: 9.99,
    commission: 0.15,
    otherVar: 0.90,        // інші змінні витрати без AI, $/платного/міс
    base: 5223,            // модельна база платних
    curAi: 0.06,           // поточні AI Insights, $/платного/міс
    lifeAfter: 4,          // місяців після першого продовження
    exposure: 5,           // 1 місяць до рішення + 4 після
    priceIn: 0.35,         // Lite, $ за 1 млн вхідних
    priceOut: 1.50,        // Lite, $ за 1 млн вихідних
    tokensIn: 1500,
    tokensOut: 200,
    callsPerMonth: 30,
    devRate: 40,           // $/год
    buildHours: 240,
    amortMonths: 12,
    supportHours: 10,
  };

  function compute(p) {
    const q = Object.assign({}, DEFAULTS, p);
    const revAfter = q.price * (1 - q.commission);
    const limit = 0.10 * revAfter;
    const perCall = (q.tokensIn * q.priceIn + q.tokensOut * q.priceOut) / 1e6;
    const featurePerUser = perCall * q.callsPerMonth;
    const fixedMonth = (q.buildHours * q.devRate) / q.amortMonths + q.supportHours * q.devRate;
    const fixedPerUser = fixedMonth / q.base;
    const gain = q.lifeAfter * (revAfter - q.otherVar);
    const pp = (ai) => (q.exposure * (ai + fixedPerUser) / gain) * 100;
    const ppNoFixed = (q.exposure * featurePerUser / gain) * 100;
    const totalAi = q.curAi + featurePerUser;
    return {
      revAfter,
      limit,
      perCall,
      featurePerUser,
      fixedMonth,
      fixedPerUser,
      totalAi,
      pctOfLimit: (totalAi / limit) * 100,
      withinLimit: totalAi <= limit,
      breakevenPp: pp(featurePerUser),
      breakevenNoFixedPp: ppNoFixed,
      baseMonthlyFeature: featurePerUser * q.base,
    };
  }

  root.PocketEconomics = { compute, DEFAULTS };
})(window);
