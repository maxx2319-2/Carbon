(async () => {
    const names = CONSTANTS.flatMap(([latex, symbol, ...n]) => n);
    console.log(`names: ${names.length} | all in SYMBOLS: ${names.every(n => SYMBOLS.has(n))} | clash with functions: ${names.filter(n => FUNCTIONS.includes(n) || MATH.includes(n)).join(", ") || "none"}`);
    console.log("LATEX " + JSON.stringify(CONSTANTS.map(c => c[0])));
    console.log("DONE");
})();
