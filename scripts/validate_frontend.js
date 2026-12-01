// Fast, dependency-free contract checks for the static browser frontend.
// Does not contact Supabase or submit any picks/results.
'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const html = fs.readFileSync('index.html', 'utf8');
const schedule = JSON.parse(fs.readFileSync('data/normalized-schedule.json', 'utf8'));
const config = fs.readFileSync('app-config.js', 'utf8');
const inline = html.match(/<script>([\s\S]*?)<\/script>/);
assert.ok(inline, 'Browser app must have an inline script');
new vm.Script(inline[1], { filename: 'index.html' });

const getFunction = (name, next) => {
  const start = inline[1].indexOf('function ' + name + '(');
  const end = inline[1].indexOf('function ' + next + '(', start + 1);
  assert.ok(start >= 0 && end > start, 'Could not locate ' + name);
  return inline[1].slice(start, end);
};

const sandbox = {
  GAMES: schedule.games,
  CONFERENCE_TEAMS: schedule.teams,
  esc: v => String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;'),
  teamDisplay: name => name,
};
vm.createContext(sandbox);
vm.runInContext([
  getFunction('weekGames', 'gamesForTeam'),
  getFunction('gamesForTeam', 'teamIsEligibleLocal'),
  getFunction('teamIsEligibleLocal', 'gameOpponent'),
  getFunction('gameOpponent', 'teamScheduleText'),
  getFunction('teamScheduleText', 'pickOptionScheduleHTML'),
  getFunction('pickOptionScheduleHTML', 'miniByeTeams'),
  getFunction('miniByeTeams', 'miniByeHTML'),
].join('\n'), sandbox);

let eligible = 0;
let miniByes = 0;
for (let week = 1; week <= 10; week++) {
  const expectedMiniByes = [];
  for (const team of schedule.teams) {
    const games = schedule.games.filter(g => g.week === week && (g.away === team || g.home === team));
    const allowed = sandbox.teamIsEligibleLocal(week, team);
    assert.equal(allowed, games.length === (week === 1 ? 1 : 2), `${team} eligibility in W${week}`);
    if (allowed) {
      eligible++;
      const rendered = sandbox.pickOptionScheduleHTML(week, team);
      assert.ok(rendered.includes('at ') || rendered.includes('vs '), 'Pick options need opponents');
      if (week > 1) {
        assert.ok(rendered.includes('MIDWEEK:') && rendered.includes('WEEKEND:'), 'Use Big Ten labels');
      }
    }
    if (week > 1 && games.length === 1) expectedMiniByes.push(team);
  }
  assert.equal(JSON.stringify(sandbox.miniByeTeams(week)), JSON.stringify(expectedMiniByes.sort()), 'W' + week + ' mini-byes');
  miniByes += expectedMiniByes.length;
}

// Future-proof rule: two games in the same bucket must remain eligible.
sandbox.GAMES = [
  { week: 2, slot: 'midweek', scheduled_date: '2027-01-05', away: 'Illinois', home: 'Iowa' },
  { week: 2, slot: 'midweek', scheduled_date: '2027-01-07', away: 'Illinois', home: 'Purdue' },
];
assert.equal(sandbox.teamIsEligibleLocal(2, 'Illinois'), true);
const sameBucket = sandbox.pickOptionScheduleHTML(2, 'Illinois');
assert.ok(sameBucket.includes('at Iowa / at Purdue'), 'Both games must be shown');
assert.ok(sameBucket.includes('WEEKEND:</span> —'), 'Empty weekend bucket must be labeled');

assert.equal(schedule.games.length, 160);
assert.equal(schedule.teams.length, 18);
assert.ok(html.includes('BIG TEN SURVIVOR'));
assert.ok(html.includes('League Spartan'));
assert.ok(html.includes('Favorite Big Ten Team'));
assert.ok(html.includes('lock at first tip time Tuesday'));
assert.ok(html.includes("['midweek','weekend']"));
assert.ok(!html.includes("sb.rpc('admin_set_game_result'"));
assert.ok(!html.includes('admin-save-result'));
assert.ok(!html.includes('Game Results</h3>'));
assert.ok(!html.includes("slot==='saturday'"));
assert.ok(!html.includes('Favorite SEC Team'));
assert.ok(!html.includes('SEC Survivor'));
assert.ok(!html.includes('2026-12'));

const configSandbox = { window: {} };
vm.runInNewContext(config, configSandbox);
const appConfig = configSandbox.window.SURVIVOR_APP_CONFIG;
assert.equal(appConfig.supabaseUrl, 'https://tqjlcetusgtoaawkrzbq.supabase.co');
assert.ok(appConfig.supabasePublishableKey.startsWith('sb_publishable_'));
assert.ok(!config.includes('sb_secret_'));
assert.ok(!config.includes('service_role'));

// Expanded standings reuses the rendered grid (and therefore its hidden-pick
// rules) without requesting privileged data or changing the normal grid.
assert.ok(html.includes('id="openFullGrid"'));
assert.ok(html.includes('id="fullGridView"'));
assert.ok(html.includes('source.cloneNode(true)'));
assert.ok(html.includes('.full-grid-table table.grid{width:100%;table-layout:fixed'));
assert.ok(html.includes('body.grid-expanded .wrap{visibility:hidden;}'), 'Full Grid must hide underlying page edges');
assert.ok(html.includes('background:var(--panel);}\n  body.grid-expanded::before'), 'Immersive mode must use deep navy behind safe-area edges');
assert.ok(!html.includes('grid-action-separator'), 'The grid hint and Full Grid link have no separator');
assert.ok(html.includes('justify-content:space-between;flex-wrap:nowrap'), 'The grid hint stays left and the Full Grid link goes right');
assert.ok(html.includes('.grid-actions .grid-hint{margin:0;font-size:10px;color:var(--text);'), 'The grid hint uses white text');
assert.ok(!html.includes('border-bottom:1px solid var(--text-dim);border-radius:0;color:var(--text);font:700 10.5px'), 'The Full Grid link has no underline');
assert.ok(html.includes('#view-grid{margin-top:-8px;}'), 'The standings sit closer to the navigation tabs');
assert.ok(!html.includes('full-grid-subtitle'), 'The Full Grid heading has no subtitle');
assert.ok(!html.includes('full-grid-help'), 'The Full Grid has no bottom help footer');
assert.ok(!html.includes('fullGridDownload'));

function testFullGridZoomGeometry() {
  const classes = new Set();
  const stage = {
    classList: { add: c => classes.add(c), remove: c => classes.delete(c) },
    style: { setProperty(name, value) { this[name] = value; } },
  };
  const table = { offsetHeight: 1000 };
  const elements = {
    fullGridView: { hidden: false },
    fullGridStage: stage,
    fullGridTable: { style: {}, querySelector: () => table },
    fullGridScroll: { clientWidth: 360, clientHeight: 600 },
    fullGridZoom: { value: 100, min: '10', max: '160' },
    fullGridZoomLabel: {},
    fitFullGrid: { setAttribute(name, value) { this[name] = value; } },
    overviewFullGrid: { setAttribute(name, value) { this[name] = value; } },
  };
  const zoomSandbox = { document: { getElementById: id => elements[id] } };
  vm.createContext(zoomSandbox);
  vm.runInContext([
    'let fullGridBaseWidth=0,fullGridBaseHeight=0,fullGridMode="fit";',
    getFunction('measureFullGrid', 'overviewGridPercent'),
    getFunction('overviewGridPercent', 'applyFullGridZoom'),
    getFunction('applyFullGridZoom', 'setFullGridZoom'),
    getFunction('setFullGridZoom', 'refreshFullGrid'),
  ].join('\n'), zoomSandbox);
  zoomSandbox.measureFullGrid();
  assert.equal(stage.style.width, '100%');
  assert.equal(zoomSandbox.overviewGridPercent(), 59);
  zoomSandbox.setFullGridZoom(59, 'overview');
  assert.equal(stage.style.width, '213px');
  assert.equal(stage.style.height, '590px');
  assert.equal(elements.overviewFullGrid['aria-pressed'], 'true');
  zoomSandbox.setFullGridZoom(100, 'fit');
  assert.equal(stage.style.width, '100%');
  assert.equal(stage.style.height, 'auto');
  assert.equal(classes.has('zoomed'), false);
}
testFullGridZoomGeometry();

function testSignupWindowGating() {
  const now = Date.now();
  const window = { open: null, lock: new Date(now + 60_000) };
  const formSandbox = {
    CONFERENCE_TEAMS: schedule.teams,
    weekInfo: () => ({ week: 1 }),
    weekOpenTime: () => window.open,
    weekDeadline: () => window.lock,
    teamIsEligibleLocal: () => true,
    teamScheduleText: () => 'vs Big Ten opponent',
    esc: value => String(value),
  };
  vm.createContext(formSandbox);
  vm.runInContext([
    getFunction('renderSignupForm', 'loginFormHTML'),
    getFunction('loginFormHTML', 'wireSignupForm'),
  ].join('\n'), formSandbox);

  const closed = formSandbox.renderSignupForm();
  assert.ok(closed.includes('Week 1 signups are not open yet'));
  assert.ok(closed.includes('Log In'), 'Returning players can still log in');
  assert.ok(!closed.includes('Sign Up & Submit Pick'), 'Closed pool cannot offer signup');

  window.open = new Date(now - 60_000);
  const open = formSandbox.renderSignupForm();
  assert.ok(open.includes('Sign Up & Submit Pick'));
  assert.ok(open.includes('Favorite Big Ten Team (optional)'));
  assert.ok(open.includes('Week 1 Pick'));
  assert.equal((open.match(/vs Big Ten opponent/g) || []).length, 18);

  window.lock = new Date(now - 1_000);
  const locked = formSandbox.renderSignupForm();
  assert.ok(locked.includes('Week 1 has locked'));
  assert.ok(!locked.includes('Sign Up & Submit Pick'));
}

async function testSingleStepSignup() {
  const fields = {
    suName: { value: 'Test Player' },
    suEmail: { value: 'test@example.invalid' },
    suPassword: { value: 'test-only-password' },
    suFanOf: { value: 'Northwestern' },
    suTeam: { value: 'Illinois' },
    signupMsg: { innerHTML: '' },
  };
  let onClick;
  let authCount = 0;
  let pickCount = 0;
  let refreshCount = 0;
  const button = {
    disabled: false,
    addEventListener(event, callback) {
      assert.equal(event, 'click');
      onClick = callback;
    },
  };
  fields.signupBtn = button;
  const signupSandbox = {
    document: { getElementById: id => fields[id] },
    sb: {
      auth: { async signUp(payload) {
        authCount++;
        assert.equal(payload.email, 'test@example.invalid');
        assert.equal(payload.options.data.name, 'Test Player');
        assert.equal(payload.options.data.fan_of, 'Northwestern');
        return { data: { session: { access_token: 'test' }, user: { id: 'test-user' } } };
      } },
      async rpc(name, payload) {
        assert.equal(name, 'submit_pick');
        assert.equal(payload.p_week, 1);
        assert.equal(payload.p_team, 'Illinois');
        pickCount++;
        return { error: null };
      },
    },
    esc: value => value,
    refreshAll: async () => { refreshCount++; },
    wireLoginForm: () => {},
    IDENTITY: null,
  };
  vm.createContext(signupSandbox);
  vm.runInContext(getFunction('wireSignupForm', 'wireLoginForm'), signupSandbox);
  signupSandbox.wireSignupForm();
  await onClick();
  assert.equal(authCount, 1);
  assert.equal(pickCount, 1);
  assert.equal(refreshCount, 1);
  assert.equal(signupSandbox.IDENTITY.id, 'test-user');
  assert.ok(fields.signupMsg.innerHTML.includes('Week 1 pick is in'));

  // A misconfigured confirmation-required project must never claim pick success.
  signupSandbox.sb.auth.signUp = async () => ({ data: { session: null, user: { id: 'test-user-2' } } });
  fields.signupMsg.innerHTML = '';
  await onClick();
  assert.equal(pickCount, 1);
  assert.ok(fields.signupMsg.innerHTML.includes('pick was not saved'));

  // A signed-in new player must receive specific recovery advice if pick RPC fails.
  signupSandbox.sb.auth.signUp = async () => ({ data: { session: { access_token: 'test' }, user: { id: 'test-user-3' } } });
  signupSandbox.sb.rpc = async () => ({ error: { message: 'picks are not open for that week' } });
  fields.signupMsg.innerHTML = '';
  await onClick();
  assert.ok(fields.signupMsg.innerHTML.includes('account was created'));
  assert.ok(fields.signupMsg.innerHTML.includes('submit your pick from My Pick'));
  assert.ok(!fields.signupMsg.innerHTML.includes('Week 1 pick is in'));

  // Once the backend has accepted the pick, a display refresh error is not a lost pick.
  signupSandbox.sb.rpc = async () => ({ error: null });
  signupSandbox.refreshAll = async () => { throw new Error('temporary network error'); };
  fields.signupMsg.innerHTML = '';
  await onClick();
  assert.ok(fields.signupMsg.innerHTML.includes('pick were saved'));
  assert.ok(fields.signupMsg.innerHTML.includes('Reload the page'));

  // Incomplete registration must never call Auth or attempt to submit a pick.
  fields.suTeam.value = '';
  fields.signupMsg.innerHTML = '';
  await onClick();
  assert.ok(fields.signupMsg.innerHTML.includes('required'));
  assert.equal(button.disabled, false);

  // A double-click during an in-flight signup must create only one account
  // and only one pick. The button must become usable again when it finishes.
  fields.suTeam.value = 'Illinois';
  let releaseSignup;
  let authCalls = 0;
  let savedPicks = 0;
  signupSandbox.refreshAll = async () => {};
  signupSandbox.sb.auth.signUp = async () => {
    authCalls++;
    await new Promise(resolve => { releaseSignup = resolve; });
    return { data: { session: { access_token: 'test' }, user: { id: 'double-click-test' } } };
  };
  signupSandbox.sb.rpc = async () => { savedPicks++; return { error: null }; };
  const first = onClick();
  await onClick();
  assert.equal(button.disabled, true);
  assert.equal(authCalls, 1);
  releaseSignup();
  await first;
  assert.equal(savedPicks, 1);
  assert.equal(button.disabled, false);
}

async function testPasswordRecovery() {
  const handlers = {};
  const clickable = id => ({
    style: { display: '' },
    addEventListener(event, callback) {
      assert.equal(event, 'click');
      handlers[id] = callback;
    },
  });
  const fields = {
    loginBtn: clickable('login'),
    logEmail: { value: 'qa@example.invalid' },
    logPassword: { value: 'old-password' },
    loginMsg: { innerHTML: '' },
    forgotLink: clickable('forgot-link'),
    forgotPanel: { style: { display: 'none' } },
    forgotBtn: clickable('forgot-submit'),
    forgotEmail: { value: 'qa@example.invalid' },
    forgotMsg: { innerHTML: '' },
  };
  let resetRequest;
  let loggedIn = false;
  let refreshed = 0;
  const recoverySandbox = {
    document: { getElementById: id => fields[id] },
    location: {
      origin: 'https://pollackelliott.github.io',
      pathname: '/big-ten-survivor-basketball-2027/',
    },
    sb: {
      auth: {
        async signInWithPassword(payload) {
          assert.equal(payload.email, 'qa@example.invalid');
          assert.equal(payload.password, 'old-password');
          loggedIn = true;
          return { error: null };
        },
        async resetPasswordForEmail(email, options) {
          resetRequest = { email, options };
          return { error: null };
        },
      },
    },
    refreshAll: async () => { refreshed++; },
    esc: value => value,
  };
  vm.createContext(recoverySandbox);
  vm.runInContext(getFunction('wireLoginForm', 'wireLogoutLink'), recoverySandbox);
  recoverySandbox.wireLoginForm();
  handlers['forgot-link']();
  assert.equal(fields.forgotPanel.style.display, 'block');
  assert.equal(fields.forgotLink.style.display, 'none');
  await handlers['forgot-submit']();
  assert.equal(resetRequest.email, 'qa@example.invalid');
  assert.equal(resetRequest.options.redirectTo,
    'https://pollackelliott.github.io/big-ten-survivor-basketball-2027/');
  assert.ok(fields.forgotMsg.innerHTML.includes('Check your email'));

  // Supabase default email delivery may refuse an ordinary non-team address.
  // The UI must show that failure, never a false message saying mail was sent.
  recoverySandbox.sb.auth.resetPasswordForEmail = async () => ({
    error: { message: 'Email address not authorized.' },
  });
  fields.forgotMsg.innerHTML = '';
  await handlers['forgot-submit']();
  assert.ok(fields.forgotMsg.innerHTML.includes('Email address not authorized'));
  assert.ok(!fields.forgotMsg.innerHTML.includes('Check your email'));
  await handlers.login();
  assert.ok(loggedIn);
  assert.equal(refreshed, 1);

  const passwordHandlers = {};
  const passwordFields = {
    myPickPanel: { innerHTML: '' },
    setNewPasswordBtn: {
      addEventListener(event, callback) {
        assert.equal(event, 'click');
        passwordHandlers.submit = callback;
      },
    },
    newPassword: { value: 'new-password' },
    resetMsg: { innerHTML: '' },
  };
  let tabClicked = 0;
  let passwordUpdated;
  let resetRefresh = 0;
  const panelSandbox = {
    document: {
      querySelector: selector => {
        assert.equal(selector, '.tab[data-tab="mypick"]');
        return { click: () => { tabClicked++; } };
      },
      getElementById: id => passwordFields[id],
    },
    sb: { auth: { async updateUser(payload) {
      passwordUpdated = payload.password;
      return { error: null };
    } } },
    refreshAll: async () => { resetRefresh++; },
    PASSWORD_RECOVERY_ACTIVE: true,
    esc: value => value,
  };
  vm.createContext(panelSandbox);
  vm.runInContext(getFunction('showPasswordResetPanel', 'showSheet'), panelSandbox);
  panelSandbox.showPasswordResetPanel();
  assert.equal(tabClicked, 1);
  assert.ok(passwordFields.myPickPanel.innerHTML.includes('Set a New Password'));
  await passwordHandlers.submit();
  assert.equal(passwordUpdated, 'new-password');
  assert.equal(panelSandbox.PASSWORD_RECOVERY_ACTIVE, false);
  assert.equal(resetRefresh, 1);
}

testSignupWindowGating();
Promise.all([testSingleStepSignup(), testPasswordRecovery()]).then(() => {
  console.log(`Frontend contract passed: 160 games, 18 teams, ${eligible} eligible team-weeks, ${miniByes} mini-byes, Big Ten theme, safe key, signup, and password recovery.`);
}).catch(err => { console.error(err); process.exitCode = 1; });
