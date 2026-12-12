"""Choose the configured standard or alternate loadout for each spawn slot."""

import bf2
import host


TEAM_IDS = (1, 2)
SLOTS = range(7)
LOCAL_PLAYER_ID = 255

kit_slots = {1: {}, 2: {}}
configured_map = None
custom_selection = {}
pending_spawn = None
handlers_registered = False
active = False


def on_console_command(command, args):
    global configured_map
    if not active or command != 'initkit' or len(args) != 5:
        return
    try:
        team, slot = map(int, args[:2])
    except ValueError:
        return
    if team in TEAM_IDS and slot in SLOTS:
        map_name = bf2.gameLogic.getMapName()
        if map_name != configured_map:
            kit_slots[1].clear()
            kit_slots[2].clear()
            custom_selection.clear()
            configured_map = map_name
        kit_slots[team][slot] = args[2:]


def on_remote_command(player_id, command):
    if not active or configured_map != bf2.gameLogic.getMapName():
        return
    fields = command.strip().lower().split()
    if not fields or fields[0] not in ('custom', 'select'):
        return
    try:
        values = map(int, fields[1:])
    except ValueError:
        return
    if not values or values[0] not in SLOTS:
        return

    local = player_id == -1
    if local:
        player_id = LOCAL_PLAYER_ID
    player = bf2.playerManager.getPlayerByIndex(player_id)
    if player is None or not player.isValid() or player.isAIPlayer():
        return
    if local and player.isRemote():
        return

    slot = values[0]
    team = player.getTeam()
    if team not in TEAM_IDS:
        return
    if fields[0] == 'select':
        # Remote clients send the normal kit request through spawnManager.setPlayerKit.
        if len(values) == 1 and local and player.getKit() != slot:
            host.rcon_invoke('spawnManager.setPlayerKit %d' % slot)
        return
    if len(values) == 2 and values[1] in (0, 1) and slot in kit_slots[team]:
        custom_selection[player_id, team, slot] = values[1]


def reset_player(player, *args):
    if not active or player is None:
        return
    for team in TEAM_IDS:
        for slot in SLOTS:
            custom_selection.pop((player.index, team, slot), None)


def set_kit(team, slot, template, soldier):
    host.rcon_invoke('gameLogic.setKit %d %d "%s" "%s"' % (team, slot, template, soldier))


def restore_standard_kits():
    global pending_spawn
    if pending_spawn is None:
        return
    player_id, team, overrides = pending_spawn
    pending_spawn = None
    for slot, standard, soldier in overrides:
        set_kit(team, slot, standard, soldier)


def on_player_spawn(player, soldier_object):
    global pending_spawn
    if not active or configured_map != bf2.gameLogic.getMapName() or player is None or player.isAlive():
        return
    restore_standard_kits()
    team = player.getTeam()
    if team not in TEAM_IDS:
        return

    human = not player.isAIPlayer()
    overrides = []
    pending_spawn = (player.index, team, overrides)
    for slot in SLOTS:
        if slot not in kit_slots[team]:
            continue
        standard, alternate, soldier = kit_slots[team][slot]
        if standard == 'empty':
            continue
        template = standard
        if human and alternate not in ('empty', standard) and custom_selection.get((player.index, team, slot), 0):
            template = alternate
            overrides.append((slot, standard, soldier))
        set_kit(team, slot, template, soldier)


def on_pickup_kit(player, kit):
    # The spawn creates and transfers the selected kit before this callback runs.
    if pending_spawn is not None and pending_spawn[0] == player.index:
        restore_standard_kits()


def on_reset(*args):
    if active:
        restore_standard_kits()
        custom_selection.clear()


def init():
    global active, handlers_registered
    if not handlers_registered:
        host.registerHandler('ConsoleSendCommand', on_console_command, 1)
        host.registerHandler('RemoteCommand', on_remote_command, 1)
        host.registerHandler('PlayerConnect', reset_player, 1)
        host.registerHandler('PlayerDisconnect', reset_player, 1)
        host.registerHandler('PlayerChangeTeams', reset_player, 1)
        host.registerHandler('Reset', on_reset, 1)
        host.registerHandler('PlayerSpawn', on_player_spawn, 1)
        host.registerHandler('PickupKit', on_pickup_kit, 1)
        handlers_registered = True
    active = True


def shutdown():
    global active, configured_map
    on_reset()
    kit_slots[1].clear()
    kit_slots[2].clear()
    configured_map = None
    active = False
