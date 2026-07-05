async function loadOpenings() {
    const response = await fetch("/api/openings");
    const openings = await response.json();

    const select = document.getElementById("openingSelect");
    openings.forEach(opening => {
        const option = document.createElement("option");
        option.value = opening;
        option.textContent = opening;
        select.appendChild(option);
    });

    loadHeatmap(openings[0]);
}


async function loadHeatmap(opening) {
    const ratingValue = document.getElementById("ratingSelect").value;
    const speedValue = document.getElementById("speedSelect").value;

    const url = `/api/mate-squares/${encodeURIComponent(opening)}/${ratingValue}/${speedValue}`;

    const response = await fetch(url);
    const data = await response.json();

    const hasData = Object.keys(data.white).length > 0 || Object.keys(data.black).length > 0;

    if (!hasData) {
        document.getElementById("whiteBoard").innerHTML = "<div style='color:#aaa; font-size:13px; padding:20px; grid-column: span 8;'>Not enough data for this combination</div>";
        document.getElementById("blackBoard").innerHTML = "<div style='color:#aaa; font-size:13px; padding:20px; grid-column: span 8;'>Not enough data for this combination</div>";
        return;
    }

    drawBoard("whiteBoard", data.white, false);
    drawBoard("blackBoard", data.black, true);
    drawLabels("whiteRankLabels", "whiteFileLabels", false);
    drawLabels("blackRankLabels", "blackFileLabels", true);
}


function drawBoard(boardId, squareCounts, flipped = false, rawCounts = false) {
    const board = document.getElementById(boardId);
    board.innerHTML = "";

    const maxCount = Math.max(...Object.values(squareCounts), 1);
    const totalCount = Object.values(squareCounts).reduce((a, b) => a + b, 0);
    const files = "abcdefgh";

    const ranks = flipped ? [1, 2, 3, 4, 5, 6, 7, 8] : [8, 7, 6, 5, 4, 3, 2, 1];
    const fileIndexes = flipped ? [7, 6, 5, 4, 3, 2, 1, 0] : [0, 1, 2, 3, 4, 5, 6, 7];

    for (const rank of ranks) {
        for (const file of fileIndexes) {
            const squareName = files[file] + rank;
            const count = squareCounts[squareName] || 0;
            const intensity = count / maxCount;

            const square = document.createElement("div");
            square.className = "square";
            const pct = totalCount > 0 ? (count / totalCount * 100) : 0;
            // In raw-counts mode, show every square with at least 1 game --
            // percentage-based hiding doesn't make sense on tiny sample sizes.
            const showColor = rawCounts ? count > 0 : pct >= 2;
            const isLight = (rank + file) % 2 === 0;

            if (showColor) {
                let r, g, b;
                if (intensity > 0.6) {
                    r = 220; g = 20; b = 0;
                } else if (intensity > 0.3) {
                    r = 235; g = 120; b = 0;
                } else {
                    r = 245; g = 200; b = 0;
                }
                square.style.backgroundColor = `rgb(${r}, ${g}, ${b})`;
                square.style.color = intensity > 0.4 ? "white" : "black";
                square.textContent = rawCounts ? count : Math.round(pct) + "%";
            } else {
                square.style.backgroundColor = isLight ? "rgb(240, 217, 181)" : "rgb(181, 136, 99)";
                square.textContent = "";
                square.style.color = "black";
            }

            board.appendChild(square);
        }
    }
}


function drawLabels(rankLabelsId, fileLabelsId, flipped = false) {
    const rankLabels = document.getElementById(rankLabelsId);
    const fileLabels = document.getElementById(fileLabelsId);
    rankLabels.innerHTML = "";
    fileLabels.innerHTML = "";

    const ranks = flipped ? [1, 2, 3, 4, 5, 6, 7, 8] : [8, 7, 6, 5, 4, 3, 2, 1];
    for (const rank of ranks) {
        const label = document.createElement("div");
        label.className = "label";
        label.textContent = rank;
        rankLabels.appendChild(label);
    }

    const files = flipped ? "hgfedcba" : "abcdefgh";
    for (const char of files) {
        const label = document.createElement("div");
        label.className = "label";
        label.textContent = char;
        fileLabels.appendChild(label);
    }
}


async function loadPersonalAnalysis() {
    const username = document.getElementById("lichessUsername").value.trim();
    const statusEl = document.getElementById("personalStatus");
    const containerEl = document.getElementById("personalBoardsContainer");
    const captionEl = document.getElementById("personalCaption");
    const badgesEl = document.getElementById("personalBadges");
    const shareEl = document.getElementById("personalShare");
 
    if (!username) {
        statusEl.textContent = "Please enter a username.";
        containerEl.style.display = "none";
        badgesEl.innerHTML = "";
        shareEl.style.display = "none";
        return;
    }
 
    const platform = document.querySelector('input[name="platform"]:checked').value;
    const platformLabel = platform === "chesscom" ? "Chess.com" : "Lichess";
    statusEl.textContent = `Fetching your games from ${platformLabel}... this may take a moment.`;
    containerEl.style.display = "none";
    captionEl.textContent = "";
    badgesEl.innerHTML = "";
    shareEl.style.display = "none";
 
    let response;
    try {
        response = await fetch(`/api/personal-analysis/${encodeURIComponent(username)}?platform=${platform}`);
    } catch (err) {
        statusEl.textContent = "Something went wrong reaching the server. Try again.";
        return;
    }
 
    if (!response.ok) {
    const platformLabel = platform === "chesscom" ? "Chess.com" : "Lichess";
    if (response.status === 404) {
        statusEl.textContent = `Couldn't find a ${platformLabel} user named "${username}".`;
    } else {
        statusEl.textContent = `${platformLabel} API is having issues right now. Try again in a moment.`;
    }
    return;
    }
 
    const data = await response.json();
 
    const hasMatedData = data.total_games > 0;
    const hasDeliveredData = data.delivered && data.delivered.total_delivered > 0;
 
    if (!hasMatedData && !hasDeliveredData) {
        statusEl.textContent = `No checkmates found for "${username}" in their recent games, in either direction.`;
        return;
    }
 
    statusEl.textContent = "";
 
    if (hasMatedData) {
        containerEl.style.display = "flex";
        captionEl.textContent = `${data.total_games} checkmate loss${data.total_games === 1 ? "" : "es"} found in your last ${data.total_games_checked} games. Numbers show raw counts, not percentages.`;
 
        drawBoard("personalWhiteBoard", data.white, false, true);
        drawBoard("personalBlackBoard", data.black, true, true);
        drawLabels("personalWhiteRankLabels", "personalWhiteFileLabels", false);
        drawLabels("personalBlackRankLabels", "personalBlackFileLabels", true);
 
        if (data.badges && data.badges.length > 0) {
            badgesEl.innerHTML = data.badges.map(badge => `
                <div style="display: inline-block; background: #2a2a2a; border: 1px solid #444; border-radius: 8px; padding: 10px 16px; margin: 6px; text-align: left; max-width: 260px;">
                    <div style="font-size: 15px; font-weight: bold;">${badge.emoji} ${badge.name}</div>
                    <div style="font-size: 12px; color: #aaa; margin-top: 4px;">${badge.description}</div>
                </div>
            `).join("");
        }
    } else {
        containerEl.style.display = "none";
        captionEl.textContent = "No checkmate losses found in your recent games. Lucky you!";
    }
 
    const deliveredSectionEl = document.getElementById("deliveredSection");
    const deliveredCaptionEl = document.getElementById("deliveredCaption");
    const deliveredBadgesEl = document.getElementById("deliveredBadges");
 
    if (hasDeliveredData) {
        deliveredSectionEl.style.display = "block";
        deliveredCaptionEl.textContent = `${data.delivered.total_delivered} checkmate${data.delivered.total_delivered === 1 ? "" : "s"} delivered by you, found in the same games.`;
 
        drawBoard("deliveredWhiteBoard", data.delivered.white, false, true);
        drawBoard("deliveredBlackBoard", data.delivered.black, true, true);
        drawLabels("deliveredWhiteRankLabels", "deliveredWhiteFileLabels", false);
        drawLabels("deliveredBlackRankLabels", "deliveredBlackFileLabels", true);
 
        if (data.delivered_badges && data.delivered_badges.length > 0) {
            deliveredBadgesEl.innerHTML = data.delivered_badges.map(badge => `
                <div style="display: inline-block; background: #2a2a2a; border: 1px solid #444; border-radius: 8px; padding: 10px 16px; margin: 6px; text-align: left; max-width: 260px;">
                    <div style="font-size: 15px; font-weight: bold;">${badge.emoji} ${badge.name}</div>
                    <div style="font-size: 12px; color: #aaa; margin-top: 4px;">${badge.description}</div>
                </div>
            `).join("");
        } else {
            deliveredBadgesEl.innerHTML = "";
        }
    } else {
        deliveredSectionEl.style.display = "none";
    }
 
    // Show share button
    if (data.share_text) {
        shareEl.style.display = "block";
        shareEl.dataset.shareText = data.share_text;
    }
}
 
function copyShareText() {
    const shareEl = document.getElementById("personalShare");
    const text = shareEl.dataset.shareText;
    if (!text) return;
 
    navigator.clipboard.writeText(text).then(() => {
        const btn = document.getElementById("shareBtn");
        const originalText = btn.textContent;
        btn.textContent = "Copied!";
        setTimeout(() => { btn.textContent = originalText; }, 2000);
    });
}


document.getElementById("openingSelect").addEventListener("change", (e) => {
    loadHeatmap(e.target.value);
});

document.getElementById("ratingSelect").addEventListener("change", () => {
    const opening = document.getElementById("openingSelect").value;
    loadHeatmap(opening);
});

document.getElementById("speedSelect").addEventListener("change", () => {
    const opening = document.getElementById("openingSelect").value;
    loadHeatmap(opening);
});

document.getElementById("lookupBtn").addEventListener("click", loadPersonalAnalysis);

document.getElementById("lichessUsername").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
        loadPersonalAnalysis();
    }
});

loadOpenings();