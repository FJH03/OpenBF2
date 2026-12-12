// [CHOSEN, not recovered] Opt-in main-thread wall times. The Win64 client owns
// the frame. The AI and renderer DLLs borrow it through ClassManager at startup.
#pragma once

#include <chrono>
#include <cstdint>

namespace bf2timing {

#define BF2_TIMING_PHASES(X) \
    X(Messages) X(IdleSleep) X(FrameSetup) X(FpsLimit) X(Input) X(Menu) X(Audio) X(Hud) \
    X(GameUpdate) X(PythonUpdate) X(FrameEvents) X(ObjectGrid) X(Ragdolls) X(FrameObjects) \
    X(FramePlayers) X(Interpolate) X(Render) X(RenderFrame) X(PostRender) X(Console) X(FrameYield) X(FrameEnd) \
    X(ServerReceive) X(ServerSend) X(ServerServices) X(ClientReceive) X(ClientSend) X(ClientPredict) \
    X(SimStep) X(SimLogic) X(SimAI) X(SimHud) X(SimEvents) X(SimPlayers) X(SimTriggers) \
    X(PlayerHuman) X(PlayerBot) X(PlayerTriggers) X(PlayerInput) X(PlayerSoldierUpdate) X(PlayerVehicleUpdate) \
    X(PlayerBotCountermeasure) X(VehicleBody) X(VehicleOccupant) X(VehicleChild) X(VehicleFx) \
    X(SimObjects) X(SimPhysics) X(SimCollision) X(SimPost) X(SimAudio) X(CollisionGrid) X(CollisionPhysics) \
    X(AiSetup) X(AiStrategy) X(AiSquad) X(AiProjectiles) X(AiBots) X(AiPost) \
    X(BotDamage) X(BotCommunication) X(BotPlan) X(BotWaypoints) X(BotDecision) X(BotPath) X(BotHearing) X(BotPerception) \
    X(PathSubmit) X(PathSearch) X(PathApply) X(PathCluster) X(PathPolygon) X(JobDispatch) X(JobMain) X(JobWait) \
    X(DrawSetup) X(DrawBegin) X(DrawWorld) X(DrawHudUpdate) X(DrawHud) X(DrawPost) X(DrawPresent) X(DrawQueryWait) X(DrawStream) \
    X(ParticleUpdate) X(ParticleDraw)

#define BF2_TIMING_ENUM(name) name,
enum Phase { BF2_TIMING_PHASES(BF2_TIMING_ENUM) PhaseCount };
#undef BF2_TIMING_ENUM

// The same AI image (built with DEDICATED=1) serves listen and dedicated hosts.
#if defined(_WIN64) && (!DEDICATED || defined(BF2_IMAGE_AIDLL))
#define BF2_TIMING_NAME(name) #name,
constexpr const char* Names[] = { BF2_TIMING_PHASES(BF2_TIMING_NAME) };
#undef BF2_TIMING_NAME

using Clock = std::chrono::steady_clock;
constexpr char RegistryKey[] = "FrameTimingV3";

struct Frame {
    std::int64_t ns[PhaseCount];
    unsigned calls[PhaseCount];
    bool recording;
};

// Bind only on the thread that initializes each image. Other threads never
// contribute elapsed time to their caller's wall-clock measurements.
inline Frame*& current()
{
    static thread_local Frame* frame = nullptr;
    return frame;
}

void endFrame(bool game, bool menu, bool focused, int ticks);
#endif
#undef BF2_TIMING_PHASES

class Scope {
public:
    Scope(const Scope&) = delete;
    Scope& operator=(const Scope&) = delete;
#if defined(_WIN64) && (!DEDICATED || defined(BF2_IMAGE_AIDLL))
    explicit Scope(Phase phase) : frame_(current()), phase_(phase)
    {
        if (frame_ && frame_->recording)
            start_ = Clock::now();
        else
            frame_ = nullptr;
    }

    ~Scope() { stop(); }

    void next(Phase phase)
    {
        if (!frame_)
            return;
        const auto now = Clock::now();
        frame_->ns[phase_] += std::chrono::duration_cast<std::chrono::nanoseconds>(now - start_).count();
        ++frame_->calls[phase_];
        start_ = now;
        phase_ = phase;
    }

    void stop()
    {
        next(phase_);
        frame_ = nullptr;
    }

private:
    Frame* frame_;
    Phase phase_;
    Clock::time_point start_;
#else
    explicit Scope(Phase) {}
    void next(Phase) {}
    void stop() {}
#endif
};

} // namespace bf2timing
