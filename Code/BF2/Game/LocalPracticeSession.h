#ifndef GAME_LOCALPRACTICESESSION_H
#define GAME_LOCALPRACTICESESSION_H

#include "../Core/SettingsRepostitory.h"
#include "../Scene/Object/PlayerManager.h"
#include "GameServer/ServerSettings.h"
#include "Main/Game.h"

namespace dice { namespace hfe {

// [CHOSEN, not recovered] Host practice options apply in offline listen games.
inline bool isOfflineListenServer()
{
    return !isDedicated() && settings && serverSettings && !serverSettings->m_internet
        && settings->boolGet("GSIsServer", false);
}

inline bool isOfflineListenHost(const world::IPlayer* player)
{
    return player && isOfflineListenServer() && world::playerManager
        && world::playerManager->getLocalHumanPlayer() == player;
}

} }

#endif
