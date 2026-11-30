(async () => {
    const log = (...a) => console.log(a.join(" "));
    const step = message => new Promise(r => { window.resume = r; console.log(message); });
    const wait = ms => new Promise(r => setTimeout(r, ms));
    const popup = () => [...document.querySelectorAll("#suggest div")].map(d => d.textContent).join(" | ") || "-";
    try {
        const mf = lines()[0], box = mf.getBoundingClientRect();
        await step(`LCLICK:${box.left + 20},${box.top + box.height / 2}`);
        for (const typed of ["pi", "eul", "eulerst", "e", "avo", "lys", "speed", "boltz", "elek", "kvad", "uende"]) {
            await step(`SLOW:${typed}`);
            await wait(150);
            log(`typed "${typed}": ${popup()}`);
            for (let i = 0; i < typed.length; i++) await step("KEY:backspace");
        }
        for (const [i, typed] of ["pi", "eulerst", "avog", "elektronm"].entries()) {
            if (i) await step("SLOW:+");
            await step(`SLOW:${typed}`);
            await step("KEY:tab");
        }
        log(`Tab on pi + eulerst + avog + elektronm: ${mf.value}`);
    } catch (e) {
        log("ERROR " + e.stack);
    }
    console.log("DONE");
})();
