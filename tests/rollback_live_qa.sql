-- Live Supabase regression: all writes stay inside this transaction.
-- Run only against the dedicated Big Ten Basketball 2027 project with
-- precisely one commissioner Auth user, no picks, no finals, Week 1 closed.
-- The script simulates commissioner JWT claims; it does not open signup.
-- IMPORTANT: execute the entire script as one SQL batch/connection.

begin;

do $setup$
begin
  perform set_config(
    'request.jwt.claim.sub',
    (select user_id::text from public.admins limit 1),
    true
  );
end;
$setup$;

do $qa$
declare
  v_admin uuid;
  v_game_id bigint;
  v_winner text;
begin
  select user_id into strict v_admin from public.admins;
  if (select count(*) from auth.users) <> 1
    or (select count(*) from public.picks) <> 0
    or (select count(*) from public.games where is_final) <> 0
    or (select opens_at from public.weeks where week = 1) is not null
  then
    raise exception 'QA preconditions failed: stop rather than touch live play';
  end if;

  -- Even this commissioner cannot submit a player pick before opening.
  begin
    perform public.submit_pick(1, 'Illinois');
    raise exception 'Expected the closed-week rejection';
  exception when others then
    if sqlerrm <> 'picks are not open for that week' then raise; end if;
  end;

  -- The open window exists only inside this transaction.
  perform public.admin_set_week_window(
    1, now() - interval '1 hour', now() + interval '1 hour',
    'QA rollback-only window'
  );
  perform public.submit_pick(1, 'Illinois');
  if (select count(*) from public.picks where player_id = v_admin and week = 1 and team = 'Illinois') <> 1 then
    raise exception 'Player RPC did not submit Week 1 pick';
  end if;

  -- Before lock, spectators see a hidden pick; the owner sees the team.
  if (select count(*) from public.get_public_board()
      where player_id = v_admin and week = 1 and team is null and not revealed) <> 1 then
    raise exception 'Unrevealed public board leaked a pick';
  end if;
  if (select count(*) from public.get_my_picks()
      where week = 1 and team = 'Illinois') <> 1 then
    raise exception 'Owner could not read their own pick';
  end if;

  -- Duplicate-team reuse and one-game-team mini-byes are rejected by admin RPC.
  begin
    perform public.admin_set_pick(v_admin, 2, 'Illinois', 'QA reuse');
    raise exception 'Expected team-reuse rejection';
  exception when others then
    if sqlerrm <> 'that player already used this team' then raise; end if;
  end;
  begin
    perform public.admin_set_pick(v_admin, 6, 'Maryland', 'QA mini-bye');
    raise exception 'Expected mini-bye rejection';
  exception when others then
    if sqlerrm <> 'that team is not eligible this week' then raise; end if;
  end;

  -- Commissioner edits, then deletion, then player resubmission.
  perform public.admin_set_pick(v_admin, 1, 'Northwestern', 'QA edit');
  if (select count(*) from public.get_my_picks()
      where week = 1 and team = 'Northwestern') <> 1 then
    raise exception 'Commissioner edit did not take effect';
  end if;
  perform public.admin_delete_pick(v_admin, 1);
  if (select count(*) from public.get_my_picks()) <> 0 then
    raise exception 'Commissioner pick deletion did not take effect';
  end if;
  perform public.submit_pick(1, 'Purdue');

  -- Commissioner can correct a final score; result winner changes accordingly.
  select id into strict v_game_id from public.games
  where week = 1 and away = 'Illinois' and home = 'Wisconsin';
  perform public.admin_set_game_result(v_game_id, 67, 66, true);
  select winner into v_winner from public.games where id = v_game_id;
  if v_winner <> 'Illinois' then
    raise exception 'Final-score winner selection failed';
  end if;
  perform public.admin_set_game_result(v_game_id, 66, 67, true);
  select winner into v_winner from public.games where id = v_game_id;
  if v_winner <> 'Wisconsin' then
    raise exception 'Commissioner score correction failed';
  end if;

  -- Locking reveals every pick to spectators and prevents player edits.
  perform public.admin_set_week_window(
    1, now() - interval '2 hours', now() - interval '1 hour',
    'QA rollback-only locked window'
  );
  if (select count(*) from public.get_public_board()
      where player_id = v_admin and week = 1 and team = 'Purdue' and revealed) <> 1 then
    raise exception 'Public board failed to reveal at lock';
  end if;
  begin
    perform public.submit_pick(1, 'Illinois');
    raise exception 'Expected the locked-week rejection';
  exception when others then
    if sqlerrm <> 'picks are locked for that week' then raise; end if;
  end;
end;
$qa$;

select 'live rollback assertions passed' as qa_result;

-- No data survives this statement, even when every assertion passes.
rollback;
