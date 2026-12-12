#ifndef BF2_GAME_PLAYER_CAPACITY_H
#define BF2_GAME_PLAYER_CAPACITY_H

#include <cmath>

namespace dice {
namespace hfe {

// [CHOSEN, not recovered] Humans and bots share this limit in every game mode.
constexpr int kPlayerCapacity = 128;

// [CHOSEN, not recovered] Twelve six-player squads per team, plus slot zero
// for unassigned players. Player updates and voice routing use four-bit IDs.
constexpr int kSquadsPerTeam = 12;
constexpr int kSquadSlots = kSquadsPerTeam + 1;
static_assert(kSquadsPerTeam <= 15, "Squad IDs must fit in four bits");

constexpr int clampPlayerCount(int count)
{
    return count < 1 ? 1 : (count > kPlayerCapacity ? kPlayerCapacity : count);
}

// [CHOSEN, not recovered] Only bots count toward the co-op ratio. As in the
// original allocation loop, team one takes the extra bot for a fractional quota.
inline int coopTeamOneBots(int bots, float percent)
{
    return static_cast<int>(std::ceil(bots * static_cast<double>(percent) / 100.0));
}

} // namespace hfe
} // namespace dice

#endif
