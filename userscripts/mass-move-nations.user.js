// ==UserScript==
// @name         NationStates Mass Mover
// @namespace    http://tampermonkey.net/
// @version      0.1
// @description  Mass move nations to regions with manual trigger
// @author       Sweeze
// @match        https://www.nationstates.net/*
// @grant        GM_setValue
// @grant        GM_getValue
// @grant        GM_deleteValue
// ==/UserScript==
(function () {
    'use strict';
    const SCRIPT_NAME = 'MassMover_v0.1_by_sweeze';
    const STORAGE_PREFIX = 'ns_mass_move_';
    // State keys
    const KEY_QUEUE = STORAGE_PREFIX + 'queue';
    const KEY_STATE = STORAGE_PREFIX + 'state'; // idle, logging_in, moving
    const KEY_INDEX = STORAGE_PREFIX + 'index';
    // UI Styling
    const UI_STYLE = `
        position: fixed;
        bottom: 10px;
        right: 10px;
        background: #222;
        color: #fff;
        padding: 15px;
        border: 1px solid #444;
        border-radius: 5px;
        z-index: 9999;
        font-family: sans-serif;
        box-shadow: 0 0 10px rgba(0,0,0,0.5);
    `;
    // Helper functions for storage
    function getQueue() {
        return JSON.parse(localStorage.getItem(KEY_QUEUE) || '[]');
    }
    function setQueue(queue) {
        localStorage.setItem(KEY_QUEUE, JSON.stringify(queue));
    }
    function getState() {
        return localStorage.getItem(KEY_STATE) || 'idle';
    }
    function setState(state) {
        localStorage.setItem(KEY_STATE, state);
    }
    function getIndex() {
        return parseInt(localStorage.getItem(KEY_INDEX) || '0', 10);
    }
    function setIndex(index) {
        localStorage.setItem(KEY_INDEX, index);
    }
    // Main Logic
    function init() {
        const state = getState();
        const urlParams = new URLSearchParams(window.location.search);
        // Setup UI for configuration if on blank page with script param
        if (window.location.href.includes('page=blank') && urlParams.get('script') === 'mass_mover') {
            renderConfigUI();
            return;
        }
        // Handle State Machine
        if (state === 'logging_in') {
            handleLoginStep();
        } else if (state === 'moving') {
            handleMoveStep();
        }
    }
    function renderConfigUI() {
        const container = document.createElement('div');
        container.style.cssText = `
            margin: 20px;
            padding: 20px;
            background: white;
            border: 1px solid #ccc;
            max-width: 800px;
        `;
        container.innerHTML = `
            <h2>NationStates Mass Mover Configuration</h2>
            <p>Enter nations to move, one per line. Format: <code>Nation,Password,Region</code> OR <code>Nation,Region</code> (if default password used)</p>
            <div style="margin-bottom: 10px;">
                <label>Default Password (optional): <input type="password" id="mm_default_password"></label>
            </div>
            <textarea id="mm_input" style="width: 100%; height: 200px; font-family: monospace;" placeholder="Nation1,password123,RegionA\nNation2,RegionB"></textarea>
            <br><br>
            <button id="mm_start" style="padding: 10px 20px; cursor: pointer;">Start Mass Move</button>
            <button id="mm_clear" style="padding: 10px 20px; cursor: pointer; margin-left: 10px;">Clear Data</button>
            <div id="mm_status" style="margin-top: 10px;"></div>
        `;
        // Inject into content area if possible, or body
        const content = document.getElementById('content') || document.body;
        content.innerHTML = '';
        content.appendChild(container);
        document.getElementById('mm_start').addEventListener('click', () => {
            const input = document.getElementById('mm_input').value;
            const defaultPass = document.getElementById('mm_default_password').value.trim();
            const lines = input.split('\n');
            const queue = [];
            for (const line of lines) {
                if (!line.trim()) continue;
                const parts = line.split(',');
                let nation = parts[0].trim();
                let password = '';
                let region = '';
                if (parts.length >= 3) {
                    password = parts[1].trim();
                    region = parts[2].trim();
                } else if (parts.length === 2) {
                    if (defaultPass) {
                        password = defaultPass;
                        region = parts[1].trim();
                    } else {
                        console.warn("Skipping line (ambiguous 2 parts without default pass):", line);
                        continue;
                    }
                } else {
                    continue;
                }
                if (nation && password && region) {
                    queue.push({
                        nation: nation,
                        password: password,
                        region: region
                    });
                }
            }
            if (queue.length === 0) {
                document.getElementById('mm_status').innerText = "No valid data found!";
                return;
            }
            setQueue(queue);
            setIndex(0);
            setState('logging_in');
            document.getElementById('mm_status').innerText = `Queued ${queue.length} nations. Starting...`;
            // Trigger first login
            setTimeout(() => {
                handleLoginStep();
            }, 1000);
        });
        document.getElementById('mm_clear').addEventListener('click', () => {
            localStorage.removeItem(KEY_QUEUE);
            localStorage.removeItem(KEY_STATE);
            localStorage.removeItem(KEY_INDEX);
            document.getElementById('mm_status').innerText = "Data cleared.";
        });
    }
    function createOverlay(text) {
        // Remove existing overlay
        const existing = document.getElementById('mm_overlay');
        if (existing) existing.remove();
        const div = document.createElement('div');
        div.id = 'mm_overlay';
        div.style.cssText = UI_STYLE;
        div.innerHTML = `<strong>Mass Mover</strong><br>${text}`;
        document.body.appendChild(div);
    }
    function handleLoginStep() {
        const queue = getQueue();
        const index = getIndex();
        if (index >= queue.length) {
            setState('idle');
            createOverlay("All operations complete!");
            return;
        }
        const item = queue[index];
        createOverlay(`Step: Login<br>Nation: ${item.nation}<br>Target: ${item.region}<br><br><strong>PRESS SPACE TO LOGIN</strong>`);
        const handler = (e) => {
            if (e.code === 'Space') {
                e.preventDefault(); // Prevent scrolling
                document.removeEventListener('keydown', handler);
                setState('moving'); // Next state will be moving
                // Post to template-overall=none with ID params in URL
                const form = document.createElement('form');
                form.method = 'POST';
                const timestamp = Date.now();
                form.action = `https://www.nationstates.net/template-overall=none?script=${SCRIPT_NAME}&userclick=${timestamp}`;
                // Add form data
                const params = {
                    'page': 'display_region',
                    'region': item.region,
                    'logging_in': '1',
                    'nation': item.nation,
                    'password': item.password,
                    'submit': 'Login'
                };
                for (const key in params) {
                    const input = document.createElement('input');
                    input.type = 'hidden';
                    input.name = key;
                    input.value = params[key];
                    form.appendChild(input);
                }
                document.body.appendChild(form);
                // Use prototype call because input name="submit" masks the function
                HTMLFormElement.prototype.submit.call(form);
            }
        };
        document.addEventListener('keydown', handler);
    }
    function handleMoveStep() {
        const queue = getQueue();
        const index = getIndex();
        const item = queue[index];
        createOverlay(`Step: Move<br>Nation: ${item.nation}<br>Target: ${item.region}<br><br><strong>PRESS SPACE TO MOVE</strong>`);
        const handler = (e) => {
            if (e.code === 'Space') {
                e.preventDefault();
                document.removeEventListener('keydown', handler);
                const moveButton = document.querySelector('button[name="move_region"]');
                if (moveButton) {
                    setState('logging_in');
                    setIndex(index + 1);
                    // Add tracking to the form action URL
                    const form = moveButton.closest('form');
                    if (form) {
                        try {
                            const actionUrl = new URL(form.action || window.location.href, window.location.href);
                            actionUrl.searchParams.set('script', SCRIPT_NAME);
                            actionUrl.searchParams.set('userclick', Date.now());
                            form.action = actionUrl.toString();
                        } catch (e) {
                            console.error("Could not update form action", e);
                        }
                    }
                    moveButton.click();
                } else {
                    createOverlay(`Error: Move button not found!<br>Are you in ${item.region}? Or already there?<br>Skipping...`);
                    setTimeout(() => {
                        setState('logging_in');
                        setIndex(index + 1);
                        window.location.reload(); // Reload to trigger next step logic
                    }, 2000);
                }
            }
        };
        document.addEventListener('keydown', handler);
    }
    // Run
    init();
})();