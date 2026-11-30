(async () => {
    const log = (...a) => console.log(a.join(" "));
    const step = message => new Promise(r => { window.resume = r; console.log(message); });
    const wait = ms => new Promise(r => setTimeout(r, ms));
    const popup = () => [...document.querySelectorAll("#suggest div")].map(d => d.innerHTML).join(" | ") || "-";
    try {
        const mf = lines()[0], box = mf.getBoundingClientRect();
        await step(`LCLICK:${box.left + 20},${box.top + box.height / 2}`);
        for (const typed of ["avo", "boltz", "elem", "elektron", "proton", "vand", "molar", "vakuump", "pi", "eul", "kvad", "uende"]) {
            await step(`SLOW:${typed}`);
            await wait(120);
            log(`typed "${typed}": ${popup()}`);
            for (let i = 0; i < typed.length; i++) await step("KEY:backspace");
        }
        for (const [i, typed] of ["avog", "boltz", "molar"].entries()) {
            if (i) await step("SLOW:+");
            await step(`SLOW:${typed}`);
            await step("KEY:tab");
        }
        log(`Tab on avog + boltz + molar: ${mf.value}`);

        window.pwned = 0;
        matches = ['<img src=x onerror="window.pwned=1">', 'x_<img src=y onerror="window.pwned=2">', '<script>window.pwned=3<\/script>'];
        active = 0;
        suggestFor = mf;
        renderSuggest();
        await wait(500);
        const items = [...document.querySelectorAll("#suggest div")];
        log(`SECURITY: code ran = ${window.pwned !== 0} | elements created inside popup = ${document.querySelectorAll("#suggest img, #suggest script, #suggest sub").length} | shown as plain text: ${items.map(d => JSON.stringify(d.textContent)).join(", ")}`);
        hideSuggest();
        await step("SLOW:+e");
        await wait(200);
    } catch (e) {
        log("ERROR " + e.stack);
    }
    console.log("DONE");
})();
