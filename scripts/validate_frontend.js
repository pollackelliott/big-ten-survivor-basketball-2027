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
      assert.ok(rendered.includes('at ') || rendered.includes('vs. '), 'Pick options need opponents');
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
assert.ok(html.includes('4:59pm Central'));
assert.ok(html.includes("['midweek','weekend']"));
assert.ok(html.includes("sb.rpc('admin_set_game_result'"));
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
}

testSingleStepSignup().then(() => {
  console.log(`Frontend contract passed: 160 games, 18 teams, ${eligible} eligible team-weeks, ${miniByes} mini-byes, Big Ten theme, safe key, and one-step signup.`);
}).catch(err => { console.error(err); process.exitCode = 1; });
