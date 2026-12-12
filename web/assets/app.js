/* Yojana Mitra web client. Plain JS, no build step.
 *
 * One chat turn = POST /api/turn, answered as a Server-Sent Events stream:
 *   event: agent   one per agent start/finish/LLM call  -> stitched into the loom
 *   event: result  the TurnResult                       -> reply, questions, results
 */
"use strict";

// ------------------------------------------------------------------ strings

const I18N = {
  en: {
    skip: "Skip to the message box",
    unofficial: "Unofficial guide · not a government website",
    unofficialShort: "Unofficial",
    startOver: "Start over",
    chat: "Chat",
    results: "Results",
    chatHeading: "Find a scholarship",
    composerLabel: "Your message",
    placeholder: "e.g. 2nd PUC, Cat 2A, ₹1.5 lakh",
    placeholderOff: "Use the answer buttons above",
    send: "Send",
    checking: "Checking…",
    tabSchemes: "Schemes",
    tabDocuments: "Documents",
    tabDetails: "Your details",
    greetTitle: "Which scholarships can the student claim?",
    greetSub: "Tell me what they study, their category and the family's yearly income, in your own words or with the answers below. I check each of the {n} schemes on Karnataka's State Scholarship Portal and show the official rule behind every answer.",
    noModel: "Typing in your own words needs the AI model, which is off on this server. Please use the answer buttons.",
    example: "Try an example student",
    exampleEcho: "Example: 2nd PUC · Category 1 · ₹1 – 2.5 lakh · passed last year",
    continue: "Continue",
    orType: "or type your answer below",
    numberHint: "Enter a number",
    youQualify: "you qualify",
    almost: "need an answer",
    notEligible: "not eligible",
    workTitle: "How this answer was made",
    working: "Agents are checking the schemes",
    stats: "{agents} agents · {time} · {calls}",
    calls0: "no model calls",
    calls1: "1 model call",
    callsN: "{n} model calls",
    legendYes: "qualify",
    legendMaybe: "need info",
    legendNo: "not eligible",
    legendModel: "model call",
    aYou: "You", aIntake: "Intake", aPlanner: "Planner", aJudge: "Judge", aClarifier: "Clarifier",
    aRanker: "Ranker", aDocuments: "Docs", aWriter: "Writer", aVerifier: "Verifier", aDirect: "Asked about",
    dFacts0: "no new facts", dFacts1: "1 new fact", dFactsN: "{n} new facts",
    dSearches: "{n} searches", dLookup: "1 lookup",
    dConds: "{n} conditions", dRuledOut: "{n} ruled out",
    dQuestions: "{n} questions", dRanked: "{n} ranked", dDocs: "{n} items",
    dModel: "model", dTemplate: "template", dPassed: "passed", dFixed: "used template", dSkipped: "not needed",
    sampTitle: "{n} scholarships, checked one by one",
    sampIntro: "Each square is one scheme on the State Scholarship Portal (ssp.karnataka.gov.in). Answer a question and they fill in.",
    sampAfter: "Each square is one scheme. Select a coloured square to see its rules.",
    lgYes: "You qualify", lgMaybe: "Need an answer", lgNo: "Not eligible", lgOut: "Ruled out early", lgNone: "Not checked yet",
    grpYes: "You qualify", grpMaybe: "Almost: answer to confirm", grpNo: "Not eligible",
    grpMaybeSub: "These fit so far. One or two answers decide them.",
    noneYet: "Nothing to show yet. Answer the questions in the chat and the schemes that fit will appear here.",
    noneFit: "No scheme fits the answers so far. If an answer was wrong, correct it in the chat, for example \"income is 2 lakh\".",
    lastDate: "Last date",
    daysLeft: "{n} days left", dayLeft: "1 day left", lastDay: "Last day today", closed: "Closed",
    noDate: "Date not published",
    benefit: "Benefit",
    rulesH: "Official rules, quoted",
    sPass: "Meets this rule", sFail: "Does not meet this rule", sUnknown: "Not known yet",
    condsH: "Check these yourself",
    mustBe: "Must be true for this student",
    stillNeed: "Still needed:",
    apply: "Apply on SSP",
    source: "Official rule text",
    unverified: "These rules were read from the official page by software and have not been checked by a person. Confirm on the SSP portal before applying.",
    docsTitle: "Collect these before you apply",
    docsIntro: "Documents for the schemes you qualify for or nearly qualify for. Ticks are kept only on this device.",
    docsNone: "Your document list appears here once a scheme fits.",
    neededFor1: "Needed for 1 scheme", neededForN: "Needed for {n} schemes",
    getIt: "Where to get it",
    detailsTitle: "What we know so far",
    detailsIntro: "To change an answer, type it in the chat, for example \"income is 3 lakh\".",
    detailsNone: "Nothing yet. Answer a question to begin.",
    privacy: "No names, phone or ID numbers are asked. Answers stay in server memory for at most 2 hours and are never written to disk.",
    errNet: "Couldn't reach Yojana Mitra. Check your connection and try again.",
    errServer: "Something went wrong while checking. Try again.",
    errExpired: "This chat expired after 2 hours of inactivity. Start over to continue.",
    errLimit: "This chat reached its limit of messages. Start over to continue.",
    errLong: "That message is too long. Please keep it under 2,000 characters.",
    errStart: "Couldn't start a chat. Check your connection and reload the page.",
    retry: "Try again",
    reload: "Reload",
  },
  kn: {
    skip: "ಸಂದೇಶ ಪೆಟ್ಟಿಗೆಗೆ ನೇರವಾಗಿ ಹೋಗಿ",
    unofficial: "ಅನಧಿಕೃತ ಮಾರ್ಗದರ್ಶಿ · ಸರ್ಕಾರಿ ಜಾಲತಾಣವಲ್ಲ",
    unofficialShort: "ಅನಧಿಕೃತ",
    startOver: "ಮತ್ತೆ ಆರಂಭಿಸಿ",
    chat: "ಸಂಭಾಷಣೆ",
    results: "ಫಲಿತಾಂಶ",
    chatHeading: "ವಿದ್ಯಾರ್ಥಿವೇತನ ಹುಡುಕಿ",
    composerLabel: "ನಿಮ್ಮ ಸಂದೇಶ",
    placeholder: "ಉದಾ: ಪಿಯುಸಿ 2, 2ಎ, ₹1.5 ಲಕ್ಷ",
    placeholderOff: "ಮೇಲಿನ ಉತ್ತರ ಬಳಸಿ",
    send: "ಕಳುಹಿಸಿ",
    checking: "ಪರಿಶೀಲಿಸುತ್ತಿದೆ…",
    tabSchemes: "ಯೋಜನೆಗಳು",
    tabDocuments: "ದಾಖಲೆಗಳು",
    tabDetails: "ನಿಮ್ಮ ವಿವರ",
    greetTitle: "ವಿದ್ಯಾರ್ಥಿಗೆ ಯಾವ ವಿದ್ಯಾರ್ಥಿವೇತನಗಳು ಸಿಗಬಹುದು?",
    greetSub: "ಅವರು ಏನು ಓದುತ್ತಿದ್ದಾರೆ, ಅವರ ಪ್ರವರ್ಗ ಮತ್ತು ಕುಟುಂಬದ ವಾರ್ಷಿಕ ಆದಾಯವನ್ನು ನಿಮ್ಮದೇ ಮಾತುಗಳಲ್ಲಿ ಅಥವಾ ಕೆಳಗಿನ ಉತ್ತರಗಳ ಮೂಲಕ ತಿಳಿಸಿ. ಕರ್ನಾಟಕ ರಾಜ್ಯ ವಿದ್ಯಾರ್ಥಿವೇತನ ಪೋರ್ಟಲ್‌ನ {n} ಯೋಜನೆಗಳನ್ನು ಒಂದೊಂದಾಗಿ ಪರಿಶೀಲಿಸಿ, ಪ್ರತಿ ಉತ್ತರದ ಹಿಂದಿನ ಅಧಿಕೃತ ನಿಯಮವನ್ನು ತೋರಿಸುತ್ತೇನೆ.",
    noModel: "ನಿಮ್ಮದೇ ಮಾತುಗಳಲ್ಲಿ ಬರೆಯಲು AI ಮಾದರಿ ಬೇಕು; ಈ ಸರ್ವರ್‌ನಲ್ಲಿ ಅದು ಆಫ್ ಆಗಿದೆ. ದಯವಿಟ್ಟು ಉತ್ತರ ಗುಂಡಿಗಳನ್ನು ಬಳಸಿ.",
    example: "ಉದಾಹರಣೆ ವಿದ್ಯಾರ್ಥಿಯೊಂದಿಗೆ ನೋಡಿ",
    exampleEcho: "ಉದಾಹರಣೆ: ದ್ವಿತೀಯ ಪಿಯುಸಿ · ಪ್ರವರ್ಗ 1 · ₹1 – 2.5 ಲಕ್ಷ · ಕಳೆದ ವರ್ಷ ಪಾಸ್",
    continue: "ಮುಂದುವರಿಸಿ",
    orType: "ಅಥವಾ ಕೆಳಗೆ ನಿಮ್ಮ ಉತ್ತರ ಬರೆಯಿರಿ",
    numberHint: "ಸಂಖ್ಯೆ ನಮೂದಿಸಿ",
    youQualify: "ನೀವು ಅರ್ಹರು",
    almost: "ಉತ್ತರ ಬೇಕು",
    notEligible: "ಅರ್ಹರಲ್ಲ",
    workTitle: "ಈ ಉತ್ತರ ಹೇಗೆ ಬಂತು",
    working: "ಏಜೆಂಟ್‌ಗಳು ಯೋಜನೆಗಳನ್ನು ಪರಿಶೀಲಿಸುತ್ತಿವೆ",
    stats: "{agents} ಏಜೆಂಟ್‌ಗಳು · {time} · {calls}",
    calls0: "ಮಾದರಿ ಕರೆ ಇಲ್ಲ",
    calls1: "1 ಮಾದರಿ ಕರೆ",
    callsN: "{n} ಮಾದರಿ ಕರೆಗಳು",
    legendYes: "ಅರ್ಹ",
    legendMaybe: "ಮಾಹಿತಿ ಬೇಕು",
    legendNo: "ಅರ್ಹರಲ್ಲ",
    legendModel: "ಮಾದರಿ ಕರೆ",
    aYou: "ನೀವು", aIntake: "ಸ್ವೀಕಾರ", aPlanner: "ಯೋಜಕ", aJudge: "ನಿರ್ಣಾಯಕ", aClarifier: "ಪ್ರಶ್ನೆ",
    aRanker: "ಶ್ರೇಣಿ", aDocuments: "ದಾಖಲೆ", aWriter: "ಬರಹಗಾರ", aVerifier: "ಪರಿಶೀಲಕ", aDirect: "ಕೇಳಿದ ಯೋಜನೆ",
    dFacts0: "ಹೊಸ ಮಾಹಿತಿ ಇಲ್ಲ", dFacts1: "1 ಹೊಸ ಮಾಹಿತಿ", dFactsN: "{n} ಹೊಸ ಮಾಹಿತಿ",
    dSearches: "{n} ಹುಡುಕಾಟ", dLookup: "1 ಹುಡುಕಾಟ",
    dConds: "{n} ಷರತ್ತು", dRuledOut: "{n} ಹೊರಗೆ",
    dQuestions: "{n} ಪ್ರಶ್ನೆ", dRanked: "{n} ಶ್ರೇಣೀಕೃತ", dDocs: "{n} ದಾಖಲೆ",
    dModel: "ಮಾದರಿ", dTemplate: "ನಮೂನೆ", dPassed: "ಸರಿ", dFixed: "ನಮೂನೆ ಬಳಸಿದೆ", dSkipped: "ಬೇಕಾಗಿಲ್ಲ",
    sampTitle: "{n} ವಿದ್ಯಾರ್ಥಿವೇತನಗಳು, ಒಂದೊಂದಾಗಿ ಪರಿಶೀಲನೆ",
    sampIntro: "ಪ್ರತಿ ಚೌಕವೂ ರಾಜ್ಯ ವಿದ್ಯಾರ್ಥಿವೇತನ ಪೋರ್ಟಲ್‌ನ (ssp.karnataka.gov.in) ಒಂದು ಯೋಜನೆ. ಪ್ರಶ್ನೆಗೆ ಉತ್ತರಿಸಿದಂತೆ ಅವು ತುಂಬುತ್ತವೆ.",
    sampAfter: "ಪ್ರತಿ ಚೌಕವೂ ಒಂದು ಯೋಜನೆ. ನಿಯಮಗಳನ್ನು ನೋಡಲು ಬಣ್ಣದ ಚೌಕವನ್ನು ಆಯ್ಕೆಮಾಡಿ.",
    lgYes: "ನೀವು ಅರ್ಹರು", lgMaybe: "ಉತ್ತರ ಬೇಕು", lgNo: "ಅರ್ಹರಲ್ಲ", lgOut: "ಮೊದಲೇ ಹೊರಗೆ", lgNone: "ಇನ್ನೂ ಪರಿಶೀಲಿಸಿಲ್ಲ",
    grpYes: "ನೀವು ಅರ್ಹರು", grpMaybe: "ಬಹುತೇಕ: ಖಚಿತಪಡಿಸಲು ಉತ್ತರಿಸಿ", grpNo: "ಅರ್ಹರಲ್ಲ",
    grpMaybeSub: "ಇದುವರೆಗೆ ಇವು ಹೊಂದುತ್ತವೆ. ಒಂದೆರಡು ಉತ್ತರಗಳು ನಿರ್ಧರಿಸುತ್ತವೆ.",
    noneYet: "ಇನ್ನೂ ಏನೂ ಇಲ್ಲ. ಸಂಭಾಷಣೆಯಲ್ಲಿ ಪ್ರಶ್ನೆಗಳಿಗೆ ಉತ್ತರಿಸಿ; ಹೊಂದುವ ಯೋಜನೆಗಳು ಇಲ್ಲಿ ಕಾಣುತ್ತವೆ.",
    noneFit: "ಇದುವರೆಗಿನ ಉತ್ತರಗಳಿಗೆ ಯಾವ ಯೋಜನೆಯೂ ಹೊಂದುವುದಿಲ್ಲ. ಉತ್ತರ ತಪ್ಪಾಗಿದ್ದರೆ ಸಂಭಾಷಣೆಯಲ್ಲಿ ಸರಿಪಡಿಸಿ, ಉದಾ: \"ಆದಾಯ 2 ಲಕ್ಷ\".",
    lastDate: "ಕೊನೆಯ ದಿನಾಂಕ",
    daysLeft: "ಇನ್ನು {n} ದಿನ", dayLeft: "ಇನ್ನು 1 ದಿನ", lastDay: "ಇಂದೇ ಕೊನೆಯ ದಿನ", closed: "ಮುಕ್ತಾಯ",
    noDate: "ದಿನಾಂಕ ಪ್ರಕಟವಾಗಿಲ್ಲ",
    benefit: "ಸೌಲಭ್ಯ",
    rulesH: "ಅಧಿಕೃತ ನಿಯಮಗಳು, ಯಥಾವತ್ತಾಗಿ",
    sPass: "ಈ ನಿಯಮ ಪೂರೈಸುತ್ತದೆ", sFail: "ಈ ನಿಯಮ ಪೂರೈಸುವುದಿಲ್ಲ", sUnknown: "ಇನ್ನೂ ತಿಳಿದಿಲ್ಲ",
    condsH: "ಇವನ್ನು ನೀವೇ ಪರಿಶೀಲಿಸಿ",
    mustBe: "ಈ ವಿದ್ಯಾರ್ಥಿಗೆ ಇದು ನಿಜವಾಗಿರಬೇಕು",
    stillNeed: "ಇನ್ನೂ ಬೇಕು:",
    apply: "SSP ಯಲ್ಲಿ ಅರ್ಜಿ ಸಲ್ಲಿಸಿ",
    source: "ಅಧಿಕೃತ ನಿಯಮ ಪಠ್ಯ",
    unverified: "ಈ ನಿಯಮಗಳನ್ನು ಅಧಿಕೃತ ಪುಟದಿಂದ ತಂತ್ರಾಂಶ ಓದಿದೆ; ಯಾರೂ ಪರಿಶೀಲಿಸಿಲ್ಲ. ಅರ್ಜಿ ಸಲ್ಲಿಸುವ ಮೊದಲು SSP ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.",
    docsTitle: "ಅರ್ಜಿ ಸಲ್ಲಿಸುವ ಮೊದಲು ಇವನ್ನು ಸಂಗ್ರಹಿಸಿ",
    docsIntro: "ನೀವು ಅರ್ಹರಾದ ಅಥವಾ ಬಹುತೇಕ ಅರ್ಹರಾದ ಯೋಜನೆಗಳ ದಾಖಲೆಗಳು. ಗುರುತುಗಳು ಈ ಸಾಧನದಲ್ಲಿ ಮಾತ್ರ ಉಳಿಯುತ್ತವೆ.",
    docsNone: "ಯಾವುದಾದರೂ ಯೋಜನೆ ಹೊಂದಿದಾಗ ದಾಖಲೆಗಳ ಪಟ್ಟಿ ಇಲ್ಲಿ ಕಾಣುತ್ತದೆ.",
    neededFor1: "1 ಯೋಜನೆಗೆ ಬೇಕು", neededForN: "{n} ಯೋಜನೆಗಳಿಗೆ ಬೇಕು",
    getIt: "ಎಲ್ಲಿ ಪಡೆಯಬೇಕು",
    detailsTitle: "ಇದುವರೆಗೆ ತಿಳಿದಿರುವುದು",
    detailsIntro: "ಉತ್ತರ ಬದಲಿಸಲು ಸಂಭಾಷಣೆಯಲ್ಲಿ ಬರೆಯಿರಿ, ಉದಾ: \"ಆದಾಯ 3 ಲಕ್ಷ\".",
    detailsNone: "ಇನ್ನೂ ಏನೂ ಇಲ್ಲ. ಆರಂಭಿಸಲು ಒಂದು ಪ್ರಶ್ನೆಗೆ ಉತ್ತರಿಸಿ.",
    privacy: "ಹೆಸರು, ಫೋನ್ ಅಥವಾ ಗುರುತಿನ ಸಂಖ್ಯೆಗಳನ್ನು ಕೇಳುವುದಿಲ್ಲ. ಉತ್ತರಗಳು ಸರ್ವರ್ ಮೆಮೊರಿಯಲ್ಲಿ ಗರಿಷ್ಠ 2 ಗಂಟೆ ಮಾತ್ರ ಇರುತ್ತವೆ; ಡಿಸ್ಕ್‌ಗೆ ಬರೆಯುವುದಿಲ್ಲ.",
    errNet: "ಯೋಜನಾ ಮಿತ್ರವನ್ನು ತಲುಪಲಾಗಲಿಲ್ಲ. ಸಂಪರ್ಕ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
    errServer: "ಪರಿಶೀಲಿಸುವಾಗ ತೊಂದರೆಯಾಯಿತು. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
    errExpired: "2 ಗಂಟೆ ಬಳಕೆ ಇಲ್ಲದ ಕಾರಣ ಈ ಸಂಭಾಷಣೆ ಮುಕ್ತಾಯವಾಯಿತು. ಮುಂದುವರಿಸಲು ಮತ್ತೆ ಆರಂಭಿಸಿ.",
    errLimit: "ಈ ಸಂಭಾಷಣೆಯ ಸಂದೇಶಗಳ ಮಿತಿ ಮುಗಿದಿದೆ. ಮುಂದುವರಿಸಲು ಮತ್ತೆ ಆರಂಭಿಸಿ.",
    errLong: "ಸಂದೇಶ ತುಂಬಾ ಉದ್ದವಾಗಿದೆ. 2,000 ಅಕ್ಷರಗಳೊಳಗೆ ಬರೆಯಿರಿ.",
    errStart: "ಸಂಭಾಷಣೆ ಆರಂಭಿಸಲಾಗಲಿಲ್ಲ. ಸಂಪರ್ಕ ಪರಿಶೀಲಿಸಿ ಪುಟವನ್ನು ಮರುಲೋಡ್ ಮಾಡಿ.",
    retry: "ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ",
    reload: "ಮರುಲೋಡ್",
  },
};

// ------------------------------------------------------------------ state

const S = {
  lang: localStorage.getItem("ym-lang") || ((navigator.language || "").toLowerCase().startsWith("kn") ? "kn" : "en"),
  sessionId: null,
  meta: null,
  schemes: [],
  byId: new Map(),
  running: false,
  result: null,
  checked: new Set(),
  docsDone: new Set(JSON.parse(localStorage.getItem("ym-docs") || "[]")),
};
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");

// ------------------------------------------------------------------ helpers

const $ = (sel, root = document) => root.querySelector(sel);

function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k === "text") el.textContent = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (v === true) el.setAttribute(k, "");
    else el.setAttribute(k, v);
  }
  for (const c of children.flat(Infinity)) {
    if (c == null || c === false) continue;
    el.append(c.nodeType ? c : document.createTextNode(String(c)));
  }
  return el;
}

const SVG_NS = "http://www.w3.org/2000/svg";
const ICONS = {
  check: "M3.5 8.5 6.5 11.5 12.5 4.5",
  cross: "M4.5 4.5l7 7M11.5 4.5l-7 7",
  unknown: null, // a stitched ring: drawn below
  ext: "M9.5 2.5h4v4M13.5 2.5 8 8M6.5 3.5h-3v9h9v-3",
  info: null,
  chev: "M4 6l4 4 4-4",
  lock: "M4.5 7.5h7v6h-7zM6 7.5V5.5a2 2 0 0 1 4 0v2",
};
function icon(name, cls = "icon") {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 16 16");
  svg.setAttribute("class", cls);
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  const add = (tag, attrs) => {
    const e = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    svg.append(e);
  };
  if (name === "unknown") add("circle", { cx: 8, cy: 8, r: 5.5, "stroke-dasharray": "2.2 2.2" });
  else if (name === "info") { add("circle", { cx: 8, cy: 8, r: 6 }); add("path", { d: "M8 7.25v3.75M8 5h.01" }); }
  else add("path", { d: ICONS[name] });
  return svg;
}

function t(key, vars) {
  let s = (I18N[S.lang] && I18N[S.lang][key]) ?? I18N.en[key] ?? key;
  for (const [k, v] of Object.entries(vars || {})) s = s.replaceAll(`{${k}}`, v);
  return s;
}
/** A UI string that follows the language switch. */
function T(key, vars, tag = "span", attrs = {}) {
  const el = h(tag, attrs, t(key, vars));
  el.dataset.t = key;
  if (vars) el.dataset.v = JSON.stringify(vars);
  return el;
}
/** Content that exists in both languages (from the data). */
function bi(en, kn, tag = "span", attrs = {}) {
  const el = h(tag, attrs);
  el.dataset.en = en ?? "";
  el.dataset.kn = kn ?? "";
  paintBi(el);
  return el;
}
function paintBi(el) {
  const useKn = S.lang === "kn" && el.dataset.kn;
  el.textContent = useKn ? el.dataset.kn : el.dataset.en;
  el.lang = useKn ? "kn" : "en";
}
const pick = (en, kn) => (S.lang === "kn" && kn ? kn : en);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function applyLang() {
  document.documentElement.lang = S.lang;
  document.querySelectorAll("[data-t]").forEach((el) => {
    el.textContent = t(el.dataset.t, el.dataset.v ? JSON.parse(el.dataset.v) : undefined);
  });
  document.querySelectorAll("[data-tp]").forEach((el) => { el.placeholder = t(el.dataset.tp); });
  document.querySelectorAll("[data-en]").forEach(paintBi);
  document.querySelectorAll(".relabel").forEach((el) => el._paint && el._paint());
  document.querySelectorAll(".lang button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === S.lang)));
  if (S.result || S.schemes.length) renderResults();
}

function formatMs(ms) {
  if (ms == null) return "";
  return ms < 1000 ? `${Math.max(1, Math.round(ms))} ms` : `${(ms / 1000).toFixed(1)} s`;
}
function formatDate(iso) {
  const d = new Date(`${iso}T00:00:00`);
  return new Intl.DateTimeFormat(S.lang === "kn" ? "kn-IN" : "en-IN", { day: "numeric", month: "short", year: "numeric" }).format(d);
}
function fieldLabel(field) {
  const l = S.meta?.field_labels?.[field];
  return l ? pick(l.en, l.kn) : field.replaceAll("_", " ");
}
function announce(text) {
  const a = $("#announcer");
  a.textContent = "";
  setTimeout(() => { a.textContent = text; }, 50);
}

// ------------------------------------------------------------------ chat log

const log = () => $("#log");
function scrollLog(force = false) {
  const el = log();
  const near = el.scrollHeight - el.scrollTop - el.clientHeight < 160;
  if (force || near) el.scrollTo({ top: el.scrollHeight, behavior: reducedMotion.matches ? "auto" : "smooth" });
}
function addUser(text) {
  log().append(h("div", { class: "msg msg-user" }, text));
  scrollLog(true);
}
function addBot() {
  const el = h("div", { class: "msg msg-bot" });
  log().append(el);
  return el;
}

function greet() {
  const el = addBot();
  const n = S.schemes.length;
  el.append(h("div", { class: "reply" },
    T("greetTitle", null, "p", { class: "greet-title" }),
    T("greetSub", { n }, "p", { class: "greet-sub" })));
  if (S.meta && !S.meta.llm) el.append(h("p", { class: "note" }, icon("info"), T("noModel")));
  const starters = ["education_level", "karnataka_category", "annual_family_income"]
    .map((f) => S.meta?.questions?.[f]).filter(Boolean);
  if (starters.length) el.append(questionBlock(starters));
  el.append(h("p", { class: "example" }, h("button", { type: "button", class: "linkish", onclick: runExample }, T("example"))));
}

const EXAMPLE = { education_level: "puc_2", karnataka_category: "cat_1", annual_family_income: "100001-250000", standard_checks: true };
function runExample() {
  send({ answers: EXAMPLE, echo: t("exampleEcho") });
}

/** Answer buttons for the clarifier's questions. Several can be answered before continuing. */
function questionBlock(questions) {
  const picked = new Map(); // field -> {value, label element}
  const form = h("form", { class: "ask" });
  const go = h("button", { type: "submit", class: "btn-primary", disabled: true }, T("continue"));
  const refresh = () => { go.disabled = picked.size === 0 || S.running; };

  questions.forEach((q, qi) => {
    const fs = h("fieldset");
    fs.append(bi(q.text, q.text_kn, "legend"));
    if (q.kind === "number") {
      const id = `q-${Date.now()}-${qi}`;
      const input = h("input", { type: "number", id, inputmode: "decimal", min: q.min ?? undefined, max: q.max ?? undefined, step: "any" });
      input.addEventListener("input", () => {
        const v = input.value.trim();
        if (v === "" || Number.isNaN(Number(v))) picked.delete(q.field);
        else picked.set(q.field, { value: Number(v), label: () => `${q.text}: ${v}` });
        refresh();
      });
      fs.append(h("div", { class: "num" }, h("label", { for: id, class: "visually-hidden" }, t("numberHint")), input));
    } else {
      const chips = h("div", { class: "chips" });
      for (const opt of q.options || []) {
        const b = h("button", { type: "button", class: "chip", "aria-pressed": "false" }, icon("check"), bi(opt.label, opt.label_kn));
        b.addEventListener("click", () => {
          const on = b.getAttribute("aria-pressed") !== "true";
          chips.querySelectorAll(".chip").forEach((c) => c.setAttribute("aria-pressed", "false"));
          if (on) {
            b.setAttribute("aria-pressed", "true");
            picked.set(q.field, { value: opt.value, label: () => pick(opt.label, opt.label_kn) });
          } else picked.delete(q.field);
          refresh();
        });
        chips.append(b);
      }
      fs.append(chips);
    }
    form.append(fs);
  });

  form.append(h("div", { class: "ask-foot" }, go, T("orType", null, "span", { class: "ask-hint" })));
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    if (!picked.size || S.running) return;
    const answers = Object.fromEntries([...picked].map(([f, p]) => [f, p.value]));
    const echo = [...picked.values()].map((p) => p.label()).join(" · ");
    send({ answers, echo });
  });
  form._refresh = refresh;
  return form;
}

function spendQuestions() {
  document.querySelectorAll(".example").forEach((e) => e.remove());
  document.querySelectorAll(".ask:not(.is-spent)").forEach((f) => {
    f.classList.add("is-spent");
    f.querySelectorAll("button, input").forEach((b) => { b.disabled = true; });
    const foot = f.querySelector(".ask-foot");
    if (foot) foot.remove();
  });
}

// ------------------------------------------------------------------ the loom

const TOP = [["user", "aYou"], ["intake", "aIntake"], ["orchestrator", "aPlanner"]];
const BOTTOM = [["condition-judge", "aJudge"], ["clarifier", "aClarifier"], ["ranker", "aRanker"],
  ["documents", "aDocuments"], ["writer", "aWriter"], ["verifier", "aVerifier"]];

class Loom {
  constructor(host) {
    this.nodes = new Map();
    this.rows = new Map();
    this.cells = new Map();
    this.checked = new Set();
    this.queue = [];
    this.playing = false;
    this.waiters = [];
    this.calls = 0;

    this.toggle = h("button", { type: "button", class: "work-toggle", "aria-expanded": "true" },
      T("workTitle", null, "strong"), h("span", { class: "stats" }, t("working")), icon("chev", "icon chev"));
    this.body = h("div", { class: "loom", role: "group" });
    this.body.setAttribute("aria-label", t("workTitle"));
    this.toggle.addEventListener("click", () => this.setOpen(this.toggle.getAttribute("aria-expanded") !== "true"));
    this.el = h("div", { class: "work" }, this.toggle, this.body);
    host.append(this.el);

    const top = h("div", { class: "loom-chain chain-top" },
      h("div", { class: "loom-legend", "aria-hidden": "true" },
        h("span", null, h("i", { class: "swatch", "data-v": "eligible" }), T("legendYes")),
        h("span", null, h("i", { class: "swatch", "data-v": "needs_info" }), T("legendMaybe")),
        h("span", null, h("i", { class: "swatch", "data-v": "not_eligible" }), T("legendNo")),
        h("span", null, h("i", { class: "dot" }), T("legendModel"))));
    TOP.forEach(([name, key], i) => {
      const n = this.makeNode(name, key, { col: 4 + i, stitchH: i > 0, rtl: false, down: i === TOP.length - 1 });
      top.append(n);
    });
    this.rowsEl = h("div", { class: "loom-rows" });
    const bottom = h("div", { class: "loom-chain chain-bottom" });
    BOTTOM.forEach(([name, key], i) => {
      const n = this.makeNode(name, key, { col: 6 - i, stitchH: i > 0, rtl: true, up: i === 0 });
      if (i === 0) n.classList.add("first");
      bottom.append(n);
    });
    this.body.append(top, this.rowsEl, bottom);
    this.setState("user", "done");
  }

  makeNode(name, key, { col, stitchH, rtl, down, up }) {
    const n = h("div", { class: "node", "data-s": "pending" });
    n.style.gridColumn = String(col);
    n.style.gridRow = "1";
    if (stitchH) n.append(h("i", { class: `st h${rtl ? " rtl" : ""}` }));
    if (down || up) n.append(h("i", { class: "st v" }));
    n.append(h("i", { class: "knot" }), T(key, null, "span", { class: "label" }), h("span", { class: "detail" }));
    this.nodes.set(name, n);
    return n;
  }

  row(name, payload) {
    if (this.rows.has(name)) return this.rows.get(name);
    const label = name === "orchestrator" ? T("aDirect") : bi(payload?.label || name.replace("search:", ""), payload?.label_kn);
    const r = h("div", { class: "lrow", "data-s": "pending" },
      h("i", { class: "st h" }), h("i", { class: "st v" }),
      h("span", { class: "name" }, h("i", { class: "knot" }), label),
      h("span", { class: "cells" }),
      h("span", { class: "count" }));
    this.rowsEl.append(r);
    this.rows.set(name, r);
    return r;
  }

  push(ev) {
    this.queue.push(ev);
    if (!this.playing) this.play();
  }

  async play() {
    this.playing = true;
    while (this.queue.length) {
      const ev = this.queue.shift();
      try { this.apply(ev); } catch (err) { console.warn("loom", err); }
      if (!reducedMotion.matches) await sleep(this.queue.length > 30 ? 10 : 26);
    }
    this.playing = false;
    this.waiters.splice(0).forEach((w) => w());
  }

  drain() {
    if (!this.playing && !this.queue.length) return Promise.resolve();
    return new Promise((r) => this.waiters.push(r));
  }

  setState(name, s) {
    const n = this.nodes.get(name);
    if (!n) return;
    n.dataset.s = s;
    if (s !== "pending") n.querySelectorAll(":scope > .st").forEach((x) => x.classList.add("on"));
  }
  /** Set a node's detail line as a translatable string, so it follows the language switch. */
  detail(name, key, vars) {
    const d = this.nodes.get(name)?.querySelector(".detail");
    if (!d) return;
    d.dataset.t = key;
    if (vars) d.dataset.v = JSON.stringify(vars); else delete d.dataset.v;
    d.textContent = t(key, vars);
  }

  apply(ev) {
    const a = ev.agent || "";
    const p = ev.payload || {};
    if (ev.type === "llm_call") {
      this.calls += 1;
      const target = a.startsWith("check:") ? null : this.nodes.get(a);
      if (target) target.classList.add("uses-model");
      return;
    }
    if (ev.type !== "agent_started" && ev.type !== "agent_finished" && ev.type !== "agent_failed") return;

    if (a.startsWith("search:")) {
      const r = this.row(a, p);
      if (ev.type === "agent_started") {
        r.dataset.s = "running";
        r.querySelectorAll(":scope > .st").forEach((x) => x.classList.add("on"));
        this.nodes.get("orchestrator")?.querySelector(".st.v")?.classList.add("on");
      } else if (ev.type === "agent_finished") {
        r.dataset.s = "done";
        if (p.of != null) r.querySelector(".count").textContent = `${p.candidates}/${p.of}`;
      } else r.dataset.s = "failed";
      return;
    }

    if (a.startsWith("check:")) {
      const id = a.slice(6);
      const r = this.row(ev.parent && ev.parent.startsWith("search:") ? ev.parent : "orchestrator", {});
      if (r.dataset.s === "pending") {
        r.dataset.s = "running";
        r.querySelectorAll(":scope > .st").forEach((x) => x.classList.add("on"));
      }
      let c = this.cells.get(id);
      if (!c) {
        const s = S.byId.get(id);
        c = h("button", { type: "button", class: "cell" });
        c.dataset.id = id;
        c._name = s ? [s.name, s.name_kn] : [p.name || id, p.name_kn];
        c.addEventListener("click", () => jumpTo(id));
        r.querySelector(".cells").append(c);
        this.cells.set(id, c);
        requestAnimationFrame(() => c.classList.add("in"));
      }
      if (ev.type === "agent_finished") {
        c.dataset.v = p.status;
        this.checked.add(id);
      }
      const status = c.dataset.v ? t({ eligible: "lgYes", needs_info: "lgMaybe", not_eligible: "lgNo" }[c.dataset.v]) : "…";
      c.setAttribute("aria-label", `${pick(...c._name)}: ${status}`);
      c.title = `${pick(...c._name)} · ${status}`;
      return;
    }

    if (!this.nodes.has(a)) return;
    const node = this.nodes.get(a);
    if (ev.type === "agent_started") { node._start = p; this.setState(a, "running"); return; }
    const st = node._start || {};
    if (ev.type === "agent_failed") { this.setState(a, "failed"); return; }
    this.setState(a, "done");
    const len = (x) => (Array.isArray(x) ? x.length : 0);
    const n = len(p.learned);
    if (a === "intake") this.detail(a, n === 0 ? "dFacts0" : n === 1 ? "dFacts1" : "dFactsN", n > 1 ? { n } : null);
    if (a === "orchestrator") len(p.targets) ? this.detail(a, "dLookup") : this.detail(a, "dSearches", { n: len(p.groups) });
    if (a === "condition-judge") p.failed ? this.detail(a, "dRuledOut", { n: p.failed }) : this.detail(a, "dConds", { n: p.conditions ?? st.conditions ?? 0 });
    if (a === "clarifier") this.detail(a, "dQuestions", { n: len(p.questions) });
    if (a === "ranker") this.detail(a, "dRanked", { n: len(p.order) });
    if (a === "documents") this.detail(a, "dDocs", { n: len(p.documents) });
    if (a === "writer") this.detail(a, p.template ? "dTemplate" : "dModel");
    if (a === "verifier") this.detail(a, p.passed ? "dPassed" : "dFixed");
  }

  finish(stats) {
    // agents the planner didn't need this turn: thread them through, marked skipped
    for (const [name, n] of this.nodes) {
      if (n.dataset.s !== "pending") continue;
      n.dataset.s = "skipped";
      n.querySelectorAll(":scope > .st").forEach((x) => x.classList.add("on"));
      this.detail(name, "dSkipped");
    }
    const calls = this.calls || stats?.llm_calls || 0;
    const s = this.toggle.querySelector(".stats");
    s._paint = () => {
      const callText = calls === 0 ? t("calls0") : calls === 1 ? t("calls1") : t("callsN", { n: calls });
      s.textContent = t("stats", { agents: stats?.agents ?? this.nodes.size, time: formatMs(stats?.duration_ms), calls: callText });
    };
    s.classList.add("relabel");
    s._paint();
    // the run is over: fold to the one-line summary so the answer leads
    setTimeout(() => this.setOpen(false), reducedMotion.matches ? 0 : 600);
  }

  setOpen(open) {
    this.toggle.setAttribute("aria-expanded", String(open));
    this.body.hidden = !open;
  }
}

// ------------------------------------------------------------------ talking to the API

async function startSession() {
  const res = await fetch("/api/session", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ language: S.lang }),
  });
  if (!res.ok) throw new Error(`session ${res.status}`);
  S.sessionId = (await res.json()).session_id;
}

async function readSSE(res, onEvent) {
  const reader = res.body.getReader();
  const dec = new TextDecoder();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let i;
    while ((i = buf.indexOf("\n\n")) >= 0) {
      const block = buf.slice(0, i);
      buf = buf.slice(i + 2);
      let event = "message";
      const data = [];
      for (const line of block.split("\n")) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        else if (line.startsWith("data:")) data.push(line.slice(5).trimStart());
      }
      if (data.length) {
        try { onEvent(event, JSON.parse(data.join("\n"))); } catch (err) { console.warn("bad event", err); }
      }
    }
  }
}

const typingOff = () => !!(S.meta && !S.meta.llm);
function applyTypingOff() {
  const input = $("#composer-input");
  if (!input) return;
  input.disabled = typingOff();
  input.dataset.tp = typingOff() ? "placeholderOff" : "placeholder";
  input.placeholder = t(input.dataset.tp);
  $("#send").disabled = S.running || typingOff();
}

function setBusy(busy) {
  S.running = busy;
  const btn = $("#send");
  btn.disabled = busy || typingOff();
  btn.querySelector("[data-t]").dataset.t = busy ? "checking" : "send";
  btn.querySelector("[data-t]").textContent = t(busy ? "checking" : "send");
  $("#panes").setAttribute("aria-busy", String(busy));
  document.querySelectorAll(".ask:not(.is-spent)").forEach((f) => f._refresh && f._refresh());
}

async function send({ message, answers, echo }) {
  if (S.running || !S.sessionId) return;
  setBusy(true);
  spendQuestions();
  document.querySelectorAll(".work").forEach((w) => w._loom && w._loom.setOpen(false));
  addUser(echo || message);
  const bot = addBot();
  const loom = new Loom(bot);
  loom.el._loom = loom;
  scrollLog(true);

  let result = null;
  let failure = null;
  try {
    const res = await fetch("/api/turn", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
      body: JSON.stringify({ session_id: S.sessionId, message: message || null, answers: answers || null, language: S.lang }),
    });
    if (!res.ok) {
      failure = res.status === 404 ? "errExpired" : res.status === 429 ? "errLimit" : res.status === 413 ? "errLong" : "errServer";
    } else {
      await readSSE(res, (event, data) => {
        if (event === "agent") loom.push(data);
        else if (event === "result") result = data;
        else if (event === "error") failure = "errServer";
      });
      await loom.drain();
      if (!result && !failure) failure = "errServer";
    }
  } catch (err) {
    console.warn(err);
    failure = "errNet";
  }

  if (failure) {
    loom.el.remove();
    const retry = () => { bot.remove(); log().lastElementChild?.remove(); setBusy(false); send({ message, answers, echo }); };
    const actions = failure === "errExpired" || failure === "errLimit"
      ? [h("button", { type: "button", class: "btn-primary", onclick: restart }, T("startOver"))]
      : failure === "errLong" ? [] : [h("button", { type: "button", class: "btn-line", onclick: retry }, T("retry"))];
    bot.append(h("div", { class: "error", role: "alert" }, T(failure, null, "p"), h("div", { class: "actions" }, actions)));
    setBusy(false);
    scrollLog(true);
    return;
  }

  loom.finish(result.stats);
  S.checked = loom.checked;
  renderTurn(bot, result);
  S.result = result;
  setBusy(false);
  renderResults();
  // bring this turn's work and reply into view, top first
  const lg = log();
  lg.scrollTo({ top: Math.max(0, bot.offsetTop - lg.offsetTop - 12), behavior: reducedMotion.matches ? "auto" : "smooth" });
}

function renderTurn(bot, r) {
  const reply = h("div", { class: "reply" });
  if (r.reply_en && r.reply_kn) {
    reply.append(bi(r.reply_en, r.reply_kn, "p"));  // fixed text: follows the language switch
  } else {
    for (const para of String(r.reply || "").split(/\n{2,}/)) {
      if (para.trim()) reply.append(h("p", { lang: r.language === "kn" ? "kn" : "en" }, para.trim()));
    }
  }
  bot.append(reply);

  const counts = [["eligible", r.eligible.length, "youQualify"], ["needs_info", r.almost.length, "almost"], ["not_eligible", r.not_eligible.length, "notEligible"]];
  const outs = counts.filter(([, n]) => n > 0).map(([v, n, key]) =>
    h("button", { type: "button", class: "outcome", onclick: () => showGroup(v) },
      h("i", { class: "swatch", "data-v": v }), h("span", { class: "n" }, n), T(key)));
  if (outs.length) bot.append(h("div", { class: "outcomes" }, outs));
  if (r.questions && r.questions.length) bot.append(questionBlock(r.questions));
  announce(reply.textContent);
}

// ------------------------------------------------------------------ results pane

function verdictOf(id) {
  const r = S.result;
  if (!r) return "none";
  if (r.eligible.some((c) => c.id === id)) return "eligible";
  if (r.almost.some((c) => c.id === id)) return "needs_info";
  if (r.not_eligible.some((c) => c.id === id)) return "not_eligible";
  return S.checked.size ? "ruled_out" : "none";
}

function renderResults() {
  renderSchemes();
  renderDocuments();
  renderDetails();
  const r = S.result;
  $("#n-schemes").textContent = r ? String(r.eligible.length + r.almost.length || "") : "";
  $("#n-documents").textContent = r && r.documents.length ? String(r.documents.length) : "";
  $("#n-details").textContent = r && r.profile.length ? String(r.profile.length) : "";
  $("#switch-count").textContent = r ? String(r.eligible.length || "") : "";
}

function sampler() {
  const groups = S.meta?.groups || {};
  const by = new Map(Object.keys(groups).map((g) => [g, []]));
  for (const s of S.schemes) {
    if (!by.has(s.group)) by.set(s.group, []);
    by.get(s.group).push(s);
  }
  const wrap = h("div", { class: "sampler" });
  for (const [g, list] of by) {
    if (!list.length) continue;
    const cells = h("div", { class: "cells", role: "list" });
    for (const s of list) {
      const v = verdictOf(s.id);
      const status = { eligible: "lgYes", needs_info: "lgMaybe", not_eligible: "lgNo", ruled_out: "lgOut", none: "lgNone" }[v];
      const label = `${pick(s.name, s.name_kn)}: ${t(status)}`;
      const jumpable = v === "eligible" || v === "needs_info" || v === "not_eligible";
      const c = jumpable
        ? h("button", { type: "button", class: "cell", "data-v": v, "aria-label": label, title: label, onclick: () => jumpTo(s.id) })
        : h("span", { class: "cell", "data-v": v, role: "img", "aria-label": label, title: label });
      cells.append(h("span", { role: "listitem", style: "display:contents" }, c));
    }
    const lbl = groups[g] ? bi(groups[g].label, groups[g].label_kn, "span", { class: "g" }) : h("span", { class: "g" }, g);
    wrap.append(h("div", { class: "sampler-row" }, lbl, cells));
  }
  const keys = S.result ? [["eligible", "lgYes"], ["needs_info", "lgMaybe"], ["not_eligible", "lgNo"], ["ruled_out", "lgOut"]] : [["none", "lgNone"]];
  wrap.append(h("div", { class: "legend" }, keys.map(([v, k]) => h("span", null, h("i", { class: "swatch", "data-v": v }), T(k)))));
  return wrap;
}

function deadlineEl(card) {
  const box = h("div", { class: "deadline" });
  if (!card.deadline) { box.append(T("noDate")); return box; }
  box.append(T("lastDate"), h("time", { datetime: card.deadline }, formatDate(card.deadline)));
  const d = card.days_left;
  if (d != null) {
    const [key, u] = d < 0 ? ["closed", "closed"] : d === 0 ? ["lastDay", "soon"] : d === 1 ? ["dayLeft", "soon"] : ["daysLeft", d <= 14 ? "soon" : ""];
    box.append(T(key, d > 1 ? { n: d } : null, "span", { class: "left", "data-u": u }));
  }
  return box;
}

function schemeCard(card) {
  const el = h("article", { class: "scheme", id: `s-${card.id}`, tabindex: "-1", "aria-labelledby": `h-${card.id}` });
  const title = bi(card.name, card.name_kn, "h4", { id: `h-${card.id}` });
  const other = S.lang === "kn" ? card.name : card.name_kn;
  el.append(h("header", { class: "scheme-head" },
    h("div", null, title,
      other && other !== title.textContent ? h("p", { class: "alt", lang: S.lang === "kn" ? "en" : "kn" }, other) : null,
      bi(card.department, card.department_kn, "p", { class: "dept" })),
    deadlineEl(card)));

  if (card.benefit) el.append(h("p", { class: "benefit" }, T("benefit", null, "b"), bi(card.benefit, card.benefit_kn)));
  if (card.summary) el.append(bi(card.summary, card.summary_kn, "p", { class: "summary" }));

  if (card.rules.length) {
    const ul = h("ul", { class: "rules" });
    const order = { fail: 0, unknown: 1, pass: 2 };
    for (const r of [...card.rules].sort((a, b) => order[a.status] - order[b.status])) {
      const why = r.status === "pass" ? h("span", { class: "visually-hidden" }, t("sPass"))
        : h("span", { class: "why" }, r.status === "fail" ? t("sFail") : `${t("sUnknown")}: ${fieldLabel(r.field)}`);
      ul.append(h("li", { class: "rule", "data-s": r.status },
        icon(r.status === "pass" ? "check" : r.status === "fail" ? "cross" : "unknown"),
        h("span", null, h("q", null, r.text), why)));
    }
    el.append(h("div", null, T("rulesH", null, "p", { class: "rules-h" }),
      card.verified_by_human ? null : h("p", { class: "unverified" }, icon("info"), T("unverified")), ul));
  }

  if (card.conditions.length) {
    const box = h("div", { class: "conds" }, T("condsH", null, "p", { class: "conds-h" }));
    for (const c of card.conditions) {
      box.append(h("div", { class: `cond${c.blocking ? " blocking" : ""}` }, icon(c.blocking ? "info" : "unknown"),
        h("span", null, c.blocking ? h("span", { class: "visually-hidden" }, `${t("mustBe")}: `) : null, bi(c.en, c.kn))));
    }
    el.append(box);
  }

  if (card.status === "needs_info" && card.missing.length) {
    el.append(h("p", { class: "need" }, T("stillNeed", null, "b"), " ", card.missing.map(fieldLabel).join(", ")));
  }

  el.append(h("footer", { class: "scheme-foot" },
    h("a", { class: "btn-line", href: card.apply_url, target: "_blank", rel: "noopener noreferrer" }, T("apply"), icon("ext")),
    h("a", { class: "src", href: card.source_url, target: "_blank", rel: "noopener noreferrer" }, T("source"))));
  if (!card.verified_by_human && !card.rules.length) el.append(h("p", { class: "unverified" }, icon("info"), T("unverified")));
  return el;
}

function renderSchemes() {
  const p = $("#panel-schemes");
  p.replaceChildren();
  const r = S.result;
  p.append(h("div", { class: "panel-head" },
    T("sampTitle", { n: S.schemes.length }, "h3"),
    T(r ? "sampAfter" : "sampIntro", null, "p")));
  p.append(sampler());

  if (!r) { p.append(T("noneYet", null, "p", { class: "empty" })); return; }
  if (!r.eligible.length && !r.almost.length) p.append(T("noneFit", null, "p", { class: "empty" }));

  if (r.eligible.length) {
    p.append(h("section", { class: "group", id: "g-eligible", "aria-labelledby": "gh-eligible" },
      h("h3", { class: "group-h", id: "gh-eligible" }, h("i", { class: "swatch", "data-v": "eligible" }), T("grpYes"), h("span", { class: "n" }, r.eligible.length)),
      h("div", { class: "cards" }, r.eligible.map(schemeCard))));
  }
  if (r.almost.length) {
    p.append(h("section", { class: "group", id: "g-needs_info", "aria-labelledby": "gh-needs_info" },
      h("h3", { class: "group-h", id: "gh-needs_info" }, h("i", { class: "swatch", "data-v": "needs_info" }), T("grpMaybe"), h("span", { class: "n" }, r.almost.length)),
      T("grpMaybeSub", null, "p", { class: "group-sub" }),
      h("div", { class: "cards" }, r.almost.map(schemeCard))));
  }
  if (r.not_eligible.length) {
    const d = h("details", { class: "group", id: "g-not_eligible" },
      h("summary", { class: "group-h" }, h("i", { class: "swatch", "data-v": "not_eligible" }), T("grpNo"), h("span", { class: "n" }, r.not_eligible.length), icon("chev", "icon chev")),
      h("ul", { class: "nolist" }, r.not_eligible.map((s) =>
        h("li", { id: `s-${s.id}`, tabindex: "-1" }, bi(s.name, s.name_kn),
          s.name_kn && s.name ? h("span", { class: "alt", lang: S.lang === "kn" ? "en" : "kn" }, S.lang === "kn" ? s.name : s.name_kn) : null))));
    p.append(d);
  }
}

function renderDocuments() {
  const p = $("#panel-documents");
  p.replaceChildren(h("div", { class: "panel-head" }, T("docsTitle", null, "h3"), T("docsIntro", null, "p")));
  const docs = S.result?.documents || [];
  if (!docs.length) { p.append(T("docsNone", null, "p", { class: "empty" })); return; }
  const list = h("ul", { class: "docs" });
  for (const d of docs) {
    const id = `doc-${d.code}`;
    const done = S.docsDone.has(d.code);
    const box = h("input", { type: "checkbox", id, checked: done });
    const li = h("li", { class: `doc${done ? " done" : ""}` }, box,
      h("div", null,
        h("label", { for: id }, bi(d.name, d.name_kn)),
        bi(d.how_to_get, d.how_to_get_kn, "p", { class: "how" }),
        h("p", { class: "meta" },
          h("span", null, d.needed_for.length === 1 ? t("neededFor1") : t("neededForN", { n: d.needed_for.length })),
          d.link ? h("a", { href: d.link, target: "_blank", rel: "noopener noreferrer" }, t("getIt"), " ↗") : null)));
    box.addEventListener("change", () => {
      if (box.checked) S.docsDone.add(d.code); else S.docsDone.delete(d.code);
      li.classList.toggle("done", box.checked);
      localStorage.setItem("ym-docs", JSON.stringify([...S.docsDone]));
    });
    list.append(li);
  }
  p.append(list);
}

function renderDetails() {
  const p = $("#panel-details");
  p.replaceChildren(h("div", { class: "panel-head" }, T("detailsTitle", null, "h3"), T("detailsIntro", null, "p")));
  const rows = S.result?.profile || [];
  if (!rows.length) p.append(T("detailsNone", null, "p", { class: "empty" }));
  else {
    const dl = h("dl", { class: "facts" });
    for (const r of rows) dl.append(h("dt", null, fieldLabel(r.field) || r.label), h("dd", null, r.value));
    p.append(dl);
  }
  p.append(h("p", { class: "privacy" }, icon("lock"), T("privacy")));
}

// ------------------------------------------------------------------ navigation

function setPane(name) {
  $("#panes").dataset.pane = name;
  document.querySelectorAll(".switch button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.pane === name)));
}
function setTab(name) {
  for (const n of ["schemes", "documents", "details"]) {
    const tab = $(`#tab-${n}`);
    const on = n === name;
    tab.setAttribute("aria-selected", String(on));
    tab.tabIndex = on ? 0 : -1;
    $(`#panel-${n}`).hidden = !on;
  }
}
function reveal(el) {
  if (!el) return;
  // scroll only the pane that holds it; the app shell itself never scrolls
  const box = el.closest(".panel, .log");
  if (box) {
    const top = el.getBoundingClientRect().top - box.getBoundingClientRect().top + box.scrollTop - 16;
    box.scrollTo({ top, behavior: reducedMotion.matches ? "auto" : "smooth" });
  }
  el.classList.remove("flash");
  void el.offsetWidth;
  el.classList.add("flash");
  el.focus({ preventScroll: true });
}
function showGroup(v) {
  setPane("results");
  setTab("schemes");
  const g = document.getElementById(`g-${v}`);
  if (g && g.tagName === "DETAILS") g.open = true;
  reveal(g);
}
function jumpTo(id) {
  setPane("results");
  setTab("schemes");
  const el = document.getElementById(`s-${id}`);
  const det = el?.closest("details");
  if (det) det.open = true;
  reveal(el);
}

async function restart() {
  if (S.running) return;
  S.result = null;
  S.checked = new Set();
  log().replaceChildren();
  setPane("chat");
  setTab("schemes");
  try {
    await startSession();
    greet();
  } catch {
    showFatal("errStart");
  }
  renderResults();
}

function showFatal(key) {
  const bot = addBot();
  bot.append(h("div", { class: "error", role: "alert" }, T(key, null, "p"),
    h("div", { class: "actions" }, h("button", { type: "button", class: "btn-line", onclick: () => location.reload() }, T("reload")))));
}

// ------------------------------------------------------------------ boot

function wire() {
  const input = $("#composer-input");
  const grow = () => { input.style.height = "auto"; input.style.height = `${Math.min(input.scrollHeight + 2, 168)}px`; };
  input.addEventListener("input", grow);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing && e.keyCode !== 229) {
      e.preventDefault();
      $("#composer").requestSubmit();
    }
  });
  $("#composer").addEventListener("submit", (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text || S.running) return;
    input.value = "";
    grow();
    send({ message: text });
  });

  document.querySelectorAll(".lang button").forEach((b) => b.addEventListener("click", () => {
    S.lang = b.dataset.lang;
    localStorage.setItem("ym-lang", S.lang);
    applyLang();
  }));
  $("#restart").addEventListener("click", restart);
  document.querySelectorAll(".switch button").forEach((b) => b.addEventListener("click", () => setPane(b.dataset.pane)));

  const tabs = ["schemes", "documents", "details"];
  tabs.forEach((n, i) => {
    const tab = $(`#tab-${n}`);
    tab.addEventListener("click", () => setTab(n));
    tab.addEventListener("keydown", (e) => {
      const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (!d) return;
      e.preventDefault();
      const next = tabs[(i + d + tabs.length) % tabs.length];
      setTab(next);
      $(`#tab-${next}`).focus();
    });
  });
}

async function boot() {
  wire();
  applyLang();
  try {
    const [meta, schemes] = await Promise.all([
      fetch("/api/meta").then((r) => (r.ok ? r.json() : Promise.reject(r.status))),
      fetch("/api/schemes").then((r) => (r.ok ? r.json() : Promise.reject(r.status))),
    ]);
    S.meta = meta;
    applyTypingOff();
    S.schemes = schemes;
    S.byId = new Map(schemes.map((s) => [s.id, s]));
    await startSession();
  } catch (err) {
    console.warn(err);
    showFatal("errStart");
    return;
  }
  greet();
  renderResults();
  applyLang();
  if (location.hash === "#example") runExample();
}

boot();
