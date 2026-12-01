(async () => {
    const log = (...a) => console.log(a.join(" "));
    const step = message => new Promise(r => { window.resume = r; console.log(message); });
    const wait = ms => new Promise(r => setTimeout(r, ms));
    const describe = () => lines().map(l => `${modeOf(l) === "section" ? "§" : ""}${strip(rawOf(l)).replace(/\\text\{(.*?)\}/g, "$1") || "(tom)"}[d${depthOf(l)}${l.classList.contains("folded") ? ",skjult" : ""}${l.dataset.collapsed ? ",lukket" : ""}]`).join("  ");
    const clickText = async el => { const b = el.getBoundingClientRect(); await step(`LCLICK:${b.left + 40},${b.top + b.height / 2}`); };
    const focused = () => { const i = lines().indexOf(document.activeElement); return i < 0 ? "-" : `linje ${i + 1}`; };
    try {
        while (!spell.ready) await wait(50);
        setSheet([["code", "\\text{Afsnit}", "section", "2"], ["code", "1+1"], ["code", "2+2"], ["code", "3+3"]]);
        await wait(300);
        const header = lines()[0];
        toggleSection(header);
        await wait(200);
        log(`A start (lukket):   ${describe()}`);
        await clickText(header);
        await step("KEY:enter");
        await wait(200);
        log(`A efter Enter:      ${describe()} | fokus: ${focused()}`);
        await step("KEY:ctrl+z");
        await wait(200);
        log(`A efter Ctrl+Z:     ${describe()}`);

        toggleSection(header);
        await wait(200);
        await clickText(header);
        await step("KEY:enter");
        await wait(200);
        log(`B åben + Enter:     ${describe()} | fokus: ${focused()}`);

        setSheet([["code", "\\text{Ydre}", "section", "4"], ["code", "\\text{Indre}", "section", "2"], ["code", "1+1"], ["code", "2+2"], ["code", "9+9"], ["code", "efter"]]);
        await wait(300);
        const inner = lines()[1];
        toggleSection(inner);
        await wait(200);
        log(`C start (indre lukket): ${describe()}`);
        await clickText(inner);
        await step("KEY:enter");
        await wait(200);
        log(`C efter Enter:          ${describe()} | fokus: ${focused()}`);
    } catch (e) {
        log("ERROR " + e.stack);
    }
    console.log("DONE");
})();
