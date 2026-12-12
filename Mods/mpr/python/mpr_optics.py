import host
import sys


THERMAL_SETTINGS = (
    ('renderer.fogColor', '0/96/96', 3),
    ('renderer.tvColor', '0.233333/1/0.233333', 3),
)
RESET_NODE = 'MprAbramsOpticsReset MprAbramsOpticsResetArmed'
LABEL_NODE = 'MprAbramsOpticsControls MprAbramsThermalToggleLabelTextNode'
LAV_DAY_SIGHT = 'LAV25Hud MprLav25DaySight'
LAV_THERMAL_SIGHT = 'LAV25Hud MprLav25ThermalSight'

saved_settings = None
thermal_polarity = -1


def log(message):
    sys.__stderr__.write('MPR optics: ' + message + '\n')
    sys.__stderr__.flush()


def read_value(command, size):
    value = host.rcon_invoke(command).strip()
    if value.lower() in ('true', 'false'):
        value = str(int(value.lower() == 'true'))
    fields = value.replace('/', ' ').split()
    if len(fields) != size:
        raise ValueError(command + ': ' + value)
    numbers = tuple(map(float, fields))
    return '/'.join(fields), numbers


def write_value(command, value, size):
    host.rcon_invoke(command + ' ' + value)
    actual, numbers = read_value(command, size)
    expected = map(float, value.split('/'))
    for got, wanted in zip(numbers, expected):
        if abs(got - wanted) > 0.002:
            raise ValueError(command + ': expected ' + value + ', got ' + actual)


def position_node(node, y):
    selected = host.rcon_invoke('hudBuilder.setActiveObject ' + node).strip().lower()
    if selected in ('1', 'true'):
        host.rcon_invoke('hudBuilder.setNodePos 0 ' + str(y))


def update_sights(active):
    if active:
        position_node(LAV_DAY_SIGHT, -1200)
        position_node(LAV_THERMAL_SIGHT, 0)
        position_node(RESET_NODE, 0)
    else:
        position_node(RESET_NODE, -700)
        position_node(LAV_THERMAL_SIGHT, -1200)
        position_node(LAV_DAY_SIGHT, 0)


def update_thermal_label():
    selected = host.rcon_invoke('hudBuilder.setActiveObject ' + LABEL_NODE).strip().lower()
    if selected in ('1', 'true'):
        key = 'HUD_COMROSE_THERMAL_WHOT'
        if thermal_polarity == -2:
            key = 'HUD_COMROSE_THERMAL_BHOT'
        host.rcon_invoke('hudBuilder.setTextNodeString ' + key)


def restore_daylight():
    global saved_settings
    if saved_settings is None:
        return
    settings = saved_settings
    saved_settings = None
    update_sights(False)
    for command, value, size in settings:
        try:
            write_value(command, value, size)
        except ValueError, error:
            log('restore failed: %s' % error)


def toggle_thermal():
    global saved_settings
    if saved_settings is not None:
        restore_daylight()
        return
    try:
        previous = []
        controls = THERMAL_SETTINGS + (
            ('renderer.tvInterference', str(thermal_polarity), 1),
            ('renderer.tvEnabled', '1', 1),
        )
        for command, value, size in controls:
            previous.append((command, read_value(command, size)[0], size))
        saved_settings = previous
        for command, value, size in controls:
            write_value(command, value, size)
        update_sights(True)
        update_thermal_label()
    except ValueError, error:
        log('unavailable: %s' % error)
        restore_daylight()


def on_command(command, args):
    global thermal_polarity
    if command == 'mpr_optics_toggle':
        toggle_thermal()
    elif command == 'mpr_optics_day':
        restore_daylight()
    elif command == 'mpr_optics_polarity':
        if saved_settings is None:
            toggle_thermal()
            return
        try:
            next_polarity = -3 - thermal_polarity
            write_value('renderer.tvInterference', str(next_polarity), 1)
            thermal_polarity = next_polarity
            update_thermal_label()
        except ValueError, error:
            log('polarity switch failed: %s' % error)
            restore_daylight()


def on_exit_vehicle(player, vehicle):
    if not player.isRemote() and not player.isAIPlayer():
        restore_daylight()


def on_reset(*args):
    global thermal_polarity
    restore_daylight()
    thermal_polarity = -1
    update_thermal_label()


def init():
    import mpr_kit_customization
    mpr_kit_customization.init()
    host.registerHandler('ConsoleSendCommand', on_command, 1)
    host.registerHandler('ExitVehicle', on_exit_vehicle, 1)
    host.registerHandler('Reset', on_reset, 1)
    log('local thermal controls loaded')


def update():
    pass


def shutdown():
    import mpr_kit_customization
    mpr_kit_customization.shutdown()
    restore_daylight()
