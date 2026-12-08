// Run from the repository root with Chromium, Playwright and the app venv available.
const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

const url = "http://127.0.0.1:7876";
const before = process.argv.includes("--before");
const python = process.env.PYTHON_BIN || "python";
const wav = Buffer.alloc(44 + 3200);
wav.write("RIFF", 0);
wav.writeUInt32LE(wav.length - 8, 4);
wav.write("WAVEfmt ", 8);
wav.writeUInt32LE(16, 16);
wav.writeUInt16LE(1, 20);
wav.writeUInt16LE(1, 22);
wav.writeUInt32LE(16000, 24);
wav.writeUInt32LE(32000, 28);
wav.writeUInt16LE(2, 32);
wav.writeUInt16LE(16, 34);
wav.write("data", 36);
wav.writeUInt32LE(wav.length - 44, 40);
const server = spawn(python, ["-B", "-c", `
import time
from unified_conversation import ConversationController
from unified_gradio import create_app

class Guard:
    def __init__(self, **options):
        pass

    def transcribe_english(self, path):
        return {"transcription": "Synthetic draft", "asr_seconds": .1}

    def translate_english(self, text, language):
        if text == "Slow turn":
            time.sleep(.8)
        if text == "Synthetic failure":
            raise RuntimeError("/private/example.wav")
        return {"translated_text": f"{language}: {text}", "translation_seconds": .2, "method": "double"}

class Visitor:
    def __init__(self, **options):
        pass

    def transcribe_visitor(self, path, *, language):
        return {"transcription": "Synthetic visitor draft", "source_language": language or "es",
                "language_probability": .9, "asr_seconds": .1}

    def translate_to_english(self, text, language, *, strict):
        assert strict
        return f"English: {text}"

controller = ConversationController(device="cpu", guard_factory=Guard, visitor_factory=Visitor)
create_app(controller).launch(server_name="127.0.0.1", server_port=7876, share=False, quiet=True)
`], { stdio: "inherit" });

async function configuration() {
    for (let tries = 0; tries < 60; tries++) {
        if (server.exitCode !== null) throw Error("Gradio exited during startup");
        try {
            const response = await fetch(url + "/config");
            if (response.ok) return await response.json();
        } catch {
            // Wait for the loopback server to start.
        }
        await new Promise(resolve => setTimeout(resolve, 200));
    }
    throw Error("Gradio startup timed out");
}

async function check() {
    const config = await configuration();
    const browser = await chromium.launch({
        executablePath: process.env.CHROMIUM_PATH || undefined,
        args: ["--no-sandbox"],
    });
    try {
        const page = await browser.newPage();
        page.setDefaultTimeout(8000);
        await page.goto(url);
        const language = page.getByRole("listbox", { name: "Visitor language" });
        const active = page.getByRole("textbox", { name: "Active language" });
        const guard = page.getByRole("textbox", { name: "English source" });
        const visitor = page.getByRole("textbox", { name: "Visitor source" });
        const send = page.getByRole("button", { name: "Send to Visitor" });
        const reset = page.getByRole("button", { name: "Reset Session" });
        const panel = page.locator(".station-panel").nth(1);
        const expectValue = async (locator, value) =>
            page.waitForFunction(([el, expected]) => el.value === expected,
                [await locator.elementHandle(), value]);
        const endpoint = name => config.dependencies.find(dep => dep.api_name === name);

        // Hold the control POST itself, so it reaches the controller after Reset.
        let captured, release, finished;
        const held = new Promise(resolve => { captured = resolve; });
        const resume = new Promise(resolve => { release = resolve; });
        const delivered = new Promise(resolve => { finished = resolve; });
        await page.route("**/gradio_api/run/predict", async route => {
            if (route.request().postDataJSON().fn_index !== endpoint("change_language").id) {
                await route.continue();
                return;
            }
            captured();
            await resume;
            const response = await route.fetch();
            await route.fulfill({ response });
            finished();
        });
        await guard.fill("Earlier draft");
        await language.click();
        await page.getByRole("option", { name: "Arabic", exact: true }).click();
        await Promise.race([held, new Promise((_, reject) =>
            setTimeout(() => reject(Error("Language request was not intercepted")), 5000))]);
        await reset.click();
        await expectValue(language, "Chinese");
        await expectValue(guard, "");
        try {
            release();
            await delivered;
            await expectValue(active, before ? "Arabic · manual" : "Chinese · manual");
            assert.equal(await language.inputValue(), "Chinese");
        } finally {
            release();
        }
        await page.unrouteAll({ behavior: "wait" });
        await guard.fill("After reset");
        await send.click();
        if (before) {
            await page.waitForTimeout(350);
            assert.equal(await panel.locator(".turn").count(), 0);
        } else {
            await panel.getByText("zh: After reset", { exact: true }).waitFor();
        }

        // Run the production Gradio JS in Chromium with deliberately reversed
        // delivery. Snapshots carry one invalidation revision and different counts.
        const gate = config.dependencies.find(dep => dep.trigger_after === endpoint("send_guard").id);
        const result = await page.evaluate(({ js, original }) => {
            const apply = Function("return (" + js + ")")();
            if (original) {
                const latest = [1, "two turns"];
                const older = [1, "one turn"];
                apply(latest, 1);
                return apply(older, latest[0])[1];
            }
            function snapshot(seq, revision, clear, text) {
                const out = Array(18).fill({ __type__: "update" });
                [out[0], out[1], out[3], out[4], out[8]] = [seq, revision, clear, clear, text];
                return out;
            }
            const latest = apply(snapshot(2, 1, 0, "two turns"), 0, 0, 0);
            const older = apply(snapshot(1, 1, 0, "one turn"), latest[0], latest[3], latest[4]);
            if (older[8].__type__ !== "update") throw Error("Older history was applied");
            const later = apply(snapshot(3, 1, 0, "three turns"), latest[0], latest[3], latest[4]);
            if (later[8] !== "three turns") throw Error("A valid same-revision response was dropped");
            const reconciled = apply(snapshot(5, 3, 2, "empty"), 3, 0, 0);
            const delayedReset = apply(snapshot(4, 2, 2, "empty"), 5, 2, 2);
            if (reconciled[12] !== null || reconciled[13] !== "" || reconciled[16] !== "" ||
                delayedReset[13].__type__ !== "update") throw Error("Delayed reset did not clear drafts safely");
            return latest[8];
        }, { js: gate.js, original: before });
        assert.equal(result, before ? "one turn" : "two turns");
        console.log(before ? "Reproduced both ordering defects." : "Delayed control rejected and reverse-delivered history preserved.");
        if (before) return;

        await guard.fill("Slow turn");
        const queued = page.waitForRequest(req => req.url().includes("/queue/join"));
        await send.click();
        await queued;
        await guard.fill("Rapid turn");
        await send.click();
        await panel.getByText("zh: Rapid turn", { exact: true }).waitFor();
        await send.click();
        await page.waitForFunction(() =>
            [...document.querySelectorAll(".station-panel:nth-of-type(2) .turn p")]
                .filter(node => node.textContent === "zh: Rapid turn").length === 2);
        const isolated = await browser.newPage();
        await isolated.goto(url);
        await isolated.locator(".station-empty").first().waitFor();
        await panel.getByRole("button", { name: "否", exact: true }).click();
        await panel.getByText("您可以继续对话。", { exact: true }).waitFor();
        for (const [station, textbox, expected] of [
            [page.locator(".station-panel").first(), guard, "Synthetic draft"],
            [panel, visitor, "Synthetic visitor draft"],
        ]) {
            await station.getByRole("button", { name: "Upload file", exact: true }).click();
            await station.locator("input[type=file]").setInputFiles({
                name: "synthetic.wav", mimeType: "audio/wav", buffer: wav,
            });
            await station.getByRole("button", { name: "Clear", exact: true }).waitFor();
            await station.getByRole("button", { name: "Transcribe Audio" }).click();
            await expectValue(textbox, expected);
        }
        await visitor.fill("Edited <visitor>");
        await page.getByRole("button", { name: "Send to Guard" }).click();
        await page.locator(".station-panel").first().getByText("English: Edited <visitor>", { exact: true }).waitFor();
        assert.equal(await page.locator(".turn visitor").count(), 0);
        await panel.getByRole("button", { name: "是", exact: true }).click();
        await panel.getByText("对话已结束。", { exact: true }).waitFor();
        await reset.click();
        await page.locator(".station-empty").first().waitFor();
        await expectValue(visitor, "");
        await guard.fill("Synthetic failure");
        await send.click();
        await expectValue(page.getByRole("textbox", { name: "Guard status" }),
            "Could not translate the message. Try again or use a shorter draft.");
        await expectValue(guard, "Synthetic failure");
        console.log("Rapid queue, repeats, audio drafts, edited sends, isolated sessions, feedback, reset and safe errors passed.");
    } finally {
        await browser.close();
    }
}

check().catch(error => { console.error(error); process.exitCode = 1; }).finally(() => server.kill());
