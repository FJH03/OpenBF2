// [CHOSEN, not recovered] Detail for the client's main-thread frame trace.
#pragma once

#if defined(_WIN64) && !DEDICATED
#include "../Core/FrameTimings.h"
#include "Objects/IObject.h"
#include "Objects/IObjectTemplate.h"
#include <string>

namespace bf2timing {
using dice::hfe::world::IObject;
using dice::hfe::world::IObjectTemplate;
using dice::hfe::world::IPlayer;

// One row per controlled non-soldier subtree, including separately controlled seats.
struct VehicleRow {
    const IObject* controlled;
    unsigned rootId, controlledId, step;
    int playerId;
    bool bot;
    std::string rootName, controlledName, slowest;
    Clock::time_point start;
    std::int64_t totalNs, slowestNs;
    std::int64_t ns[VehicleFx - VehicleBody + 1];
    unsigned calls[VehicleFx - VehicleBody + 1];
};

extern thread_local VehicleRow* activeVehicle;

class VehicleScope {
public:
    VehicleScope(IObject* controlled, IPlayer* player, bool bot);
    ~VehicleScope();
private:
    bool tracing_;
};

// Time handleUpdate alone. The traversal visits occupants and children after it returns.
class VehicleNode {
public:
    explicit VehicleNode(IObject* object) : row_(activeVehicle)
    {
        if (row_)
        {
            type_ = object->getTemplate();
            body_ = object == row_->controlled;
            start_ = Clock::now();
        }
    }
    ~VehicleNode()
    {
        if (row_)
            record(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now() - start_).count());
    }
private:
    void record(std::int64_t elapsed);
    VehicleRow* row_;
    const IObjectTemplate* type_;
    bool body_;
    Clock::time_point start_;
};

// The input, spawned game object and visible-effect path can occur in different frames.
void smokeEvent(const char* stage, IObject* source, IPlayer* player, IObject* spawned = nullptr);
bool smokeName(const std::string& name);
} // namespace bf2timing
#endif
