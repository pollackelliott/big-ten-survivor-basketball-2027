'use strict';
// Real browser + Auth + RPC integration test against disposable local Supabase.
// This script refuses to run against the production project.
const { chromium } = require('playwright');
const { execFileSync, spawn } = require('node:child_process');
const fs = require('node:fs');
const crypto = require('node:crypto');

function requiredStatus(name, status) {
  const row = status.split(/\r?\n/).find(line => line.startsWith(name + '='));
  if (!row) throw new Error('supabase status lacks ' + name);
  return row.slice(name.length + 1).trim().replace(/^["']|["']$/g, '');
}

async function rest(method, url, key, body) {
  const resp = await fetch(url, {
    method,
    headers: {
      apikey: key,
      Authorization: 'Bearer ' + key,
      'Content-Type': 'application/json',
      Prefer: 'return=representation'
    },
    ...(body === undefined ? {} : { body: JSON.stringify(body) })
  });
  const text = await resp.text();
  let data;
  try { data = JSON.parse(text); } catch { data = text; }
  if (!resp.ok) throw new Error(method + ' ' + new URL(url).pathname +
                                  ' HTTP ' + resp.status + ': ' +
                                  JSON.stringify(data).slice(0, 350));
  return data;
}

async function main() {
  const status = execFileSync('supabase', ['status', '-o', 'env'], {
    encoding: 'utf8'
  });
  const api = requiredStatus('API_URL', status);
  const anon = requiredStatus('ANON_KEY', status);
  const service = requiredStatus('SERVICE_ROLE_KEY', status);
  if (!/^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(api)) {
    throw new Error('Refusing non-local Supabase API: ' + api);
  }

  // Seed all actual season matchups against local Postgres/Auth.
  execFileSync('python3', ['scripts/initialize_season.py'], {
    stdio: 'inherit',
    env: { ...process.env, SUPABASE_URL: api, SUPABASE_SECRET_KEY: service }
  });
  const opens = new Date(Date.now() - 5 * 60000).toISOString();
  const locks = new Date(Date.now() + 30 * 60000).toISOString();
  await rest('PATCH', api + '/rest/v1/weeks?week=eq.1', service, {
    opens_at: opens,
    locks_at: locks
  });

  // Change only the ephemeral GitHub Actions checkout, never the committed
  // browser configuration or production GitHub Pages.
  fs.writeFileSync('app-config.js', 'window.SURVIVOR_APP_CONFIG = ' +
    JSON.stringify({
      year: 2027, weeks: 10, supabaseUrl: api, supabasePublishableKey: anon
    }) + ';\n');

  const server = spawn('python3', ['-m', 'http.server', '8765',
    '--bind', '127.0.0.1'], { stdio: 'ignore' });
  const email = 'qa-bten-' + crypto.randomBytes(8).toString('hex') +
                '@example.test';
  const password = 'BtenQA!' + crypto.randomBytes(15).toString('hex');
  const playerName = 'QA Integrated Signup';
  let browser;
  let userId;
  try {
    for (let i = 0; i < 30; i++) {
      try {
        const r = await fetch('http://127.0.0.1:8765/');
        if (r.ok) break;
      } catch {}
      await new Promise(resolve => setTimeout(resolve, 250));
    }

    browser = await chromium.launch({ headless: true });
    const page = await browser.newPage({ viewport: { width: 1250, height: 850 } });
    await page.goto('http://127.0.0.1:8765/', {
      waitUntil: 'domcontentloaded'
    });
    await page.locator('#view-grid .grid').waitFor({ timeout: 45000 });
    await page.locator('.tab[data-tab="mypick"]').click();
    await page.locator('#signupBtn').waitFor({ timeout: 15000 });

    const optionCount = await page.locator('#suTeam option').count();
    if (optionCount !== 19) {
      throw new Error('Expected blank plus 18 teams, got ' + optionCount);
    }
    await page.locator('#suName').fill(playerName);
    await page.locator('#suEmail').fill(email);
    await page.locator('#suPassword').fill(password);
    await page.locator('#suFanOf').selectOption('Northwestern');
    await page.locator('#suTeam').selectOption('Northwestern');
    await page.locator('#signupBtn').click();

    // The page may redraw immediately after a successful single-action pick.
    let result;
    for (let attempt = 0; attempt < 40; attempt++) {
      const rows = await rest('GET',
        api + '/rest/v1/players?name=eq.' +
        encodeURIComponent(playerName) +
        '&select=id,name,fan_of', service);
      if (rows.length === 1) {
        userId = rows[0].id;
        const picks = await rest('GET',
          api + '/rest/v1/picks?player_id=eq.' + userId +
          '&select=week,team', service);
        if (picks.length === 1) {
          result = { player: rows[0], picks };
          break;
        }
      }
      await new Promise(resolve => setTimeout(resolve, 250));
    }
    if (!result) {
      const msg = await page.locator('#signupMsg').textContent()
        .catch(() => '');
      throw new Error('Signup+pick did not persist. UI: ' + msg);
    }
    if (result.player.fan_of !== 'Northwestern' ||
        result.picks[0].week !== 1 ||
        result.picks[0].team !== 'Northwestern') {
      throw new Error('Saved signup/pick/fandom differs from selected values');
    }

    const board = await rest('POST',
      api + '/rest/v1/rpc/get_public_board', anon, {});
    const hidden = board.find(row => row.player_id === userId &&
                                    row.week === 1);
    if (!hidden || hidden.team !== null || hidden.revealed !== false) {
      throw new Error('Week 1 pick was not hidden before lock');
    }
    const mine = await rest('GET',
      api + '/rest/v1/picks?player_id=eq.' + userId +
      '&select=week,team', service);
    if (mine.length !== 1) throw new Error('Expected exactly one pick');
    console.log('PASS: real signup returned an active session and saved Week 1 pick');
    console.log('PASS: actual player profile, Northwestern fandom and pick match');
    console.log('PASS: pick remains hidden from anonymous public board');
    console.log('PASS: 18 eligible teams were offered in one-step signup');
  } finally {
    if (browser) await browser.close();
    server.kill('SIGTERM');
    if (userId) {
      await rest('DELETE', api + '/auth/v1/admin/users/' + userId, service);
      const profiles = await rest('GET',
        api + '/rest/v1/players?id=eq.' + userId + '&select=id', service);
      if (profiles.length !== 0) throw new Error('QA profile not cleaned up');
      console.log('PASS: local QA user, profile and pick removed');
    }
  }
}

main().catch(error => {
  console.error('FAIL: ' + error.stack);
  process.exitCode = 1;
});
