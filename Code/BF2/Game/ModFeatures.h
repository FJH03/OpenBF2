#ifndef GAME_MODFEATURES_H
#define GAME_MODFEATURES_H

#include "Utility/Vars.h"

namespace dice { namespace hfe { namespace modFeatures {

// [CHOSEN, not recovered] Mods opt in through Vars.set in ServerArchives.con.
// Vars owns the live integers for the lifetime of the process.
inline bool vehicleWeaponClearance()
{
    static const int* const enabled = Vars::getInt("vehicle-weapon-clearance", 0);
    return *enabled != 0;
}

inline bool hostSquadAccess()
{
    static const int* const enabled = Vars::getInt("host-squad-access", 0);
    return *enabled != 0;
}

inline bool hostKitUnlocks()
{
    static const int* const enabled = Vars::getInt("host-kit-unlocks", 0);
    return *enabled != 0;
}

} } }

#endif
