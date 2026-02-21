// ==UserScript==
// @name         NationStates Nation Founder Tracker
// @namespace    http://tampermonkey.net/
// @version      1.2
// @description  Track and copy list of founded nations
// @author       You
// @match        https://www.nationstates.net/*
// @grant        none
// ==/UserScript==

(function() {
    'use strict';

    const STORAGE_KEY = 'ns_founded_nations';

    // Get founded nations from localStorage
    function getFoundedNations() {
        const stored = localStorage.getItem(STORAGE_KEY);
        return stored ? JSON.parse(stored) : [];
    }

    // Save founded nations to localStorage
    function saveFoundedNations(nations) {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(nations));
    }

    // Add nation to the list
    function addFoundedNation(nationName) {
        const nations = getFoundedNations();
        if (!nations.includes(nationName)) {
            nations.push(nationName);
            saveFoundedNations(nations);
        }
        return nations.length;
    }

    // Create and inject the copy button
    function createCopyButton() {
        const nations = getFoundedNations();
        const count = nations.length;

        const button = document.createElement('button');
        button.id = 'ns-founder-tracker-btn';
        button.textContent = `${count}`;
        button.style.cssText = `
            position: fixed;
            top: 10px;
            right: 10px;
            z-index: 10000;
            padding: 10px 15px;
            background-color: #4CAF50;
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-weight: bold;
            font-size: 14px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.2);
        `;

        button.addEventListener('click', function() {
            const nations = getFoundedNations();
            const nationList = nations.join('\n');
            
            navigator.clipboard.writeText(nationList).then(function() {
                // Visual feedback
                button.textContent = 'Copied!';
                button.style.backgroundColor = '#2196F3';
                setTimeout(function() {
                    button.textContent = `${nations.length}`;
                    button.style.backgroundColor = '#4CAF50';
                }, 1500);
            }).catch(function(err) {
                console.error('Failed to copy: ', err);
                alert('Failed to copy to clipboard');
            });
        });

        button.addEventListener('mouseenter', function() {
            button.style.backgroundColor = '#45a049';
        });

        button.addEventListener('mouseleave', function() {
            if (button.textContent !== 'Copied!') {
                button.style.backgroundColor = '#4CAF50';
            }
        });

        return button;
    }

    // Update button count
    function updateButtonCount() {
        const button = document.getElementById('ns-founder-tracker-btn');
        if (button) {
            const count = getFoundedNations().length;
            if (button.textContent !== 'Copied!') {
                button.textContent = `${count}`;
            }
        }
    }

    // Check if nation was just founded
    function checkForNewFoundation() {
        const urlParams = new URLSearchParams(window.location.search);
        if (urlParams.get('founded') === 'new') {
            // Extract nation name from URL (format: /nation=nation_name)
            const pathMatch = window.location.pathname.match(/\/nation=([^\/]+)/);
            if (pathMatch && pathMatch[1]) {
                const nationName = pathMatch[1];
                addFoundedNation(nationName);
                updateButtonCount();
            }
        }
    }

    // Check if we should show the button on this page
    function shouldShowButton() {
        const urlParams = new URLSearchParams(window.location.search);
        const founded = urlParams.get('founded');
        const url = window.location.href;
        
        return founded === 'new' ||
               url.includes('page=create_nation');
    }

    // Initialize
    function init() {
        // Check for new foundation
        checkForNewFoundation();

        // Add button to page only on specific pages
        if (shouldShowButton()) {
            const button = createCopyButton();
            document.body.appendChild(button);
        }
    }

    // Wait for page to load
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();