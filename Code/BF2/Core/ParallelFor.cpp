// [CHOSEN, not recovered] Reuse workers across simulation steps. Only the owner
// dispatches work, so a batch needs no per-job allocation or cross-frame queue.
#include "ParallelFor.h"
#include "FrameTimings.h"
#if defined(_WIN64)
#include "ClassManager.h"
#endif

#include <algorithm>
#include <condition_variable>
#include <cstdio>
#include <cstdlib>
#include <mutex>
#include <system_error>
#include <thread>
#include <vector>

#if defined(_WIN32)
#include <windows.h>
#endif

namespace dice {
namespace hfe {
#if defined(_WIN64)
extern ClassManager* classManager;
#endif
namespace jobs {
namespace {

unsigned workerCount()
{
    unsigned logical = (std::max)(1u, std::thread::hardware_concurrency());
    unsigned cores = 0;
#if defined(_WIN32)
    DWORD_PTR allowed, system;
    if (GetProcessAffinityMask(GetCurrentProcess(), &allowed, &system) && allowed) {
        logical = 0;
        for (DWORD_PTR bits = allowed; bits; bits &= bits - 1)
            ++logical;

        DWORD bytes = 0;
        GetLogicalProcessorInformation(nullptr, &bytes);
        std::vector<SYSTEM_LOGICAL_PROCESSOR_INFORMATION> info(bytes / sizeof(SYSTEM_LOGICAL_PROCESSOR_INFORMATION));
        if (GetLogicalProcessorInformation(info.data(), &bytes)) {
            for (const auto& entry : info)
                if (entry.Relationship == RelationProcessorCore && (entry.ProcessorMask & allowed))
                    ++cores;
        }
    }
#endif
    if (const char* value = std::getenv("BF2_WORKERS")) {
        char* end;
        const long requested = std::strtol(value, &end, 10);
        if (end != value && !*end && requested >= 0)
            return (std::min)(static_cast<unsigned>(requested), logical - 1);
        std::fprintf(stderr, "Invalid BF2_WORKERS, using automatic worker count\n");
    }
    return (cores ? cores : logical) - 1;
}

struct Pool {
    std::vector<std::thread> workers;
    std::mutex mutex;
    std::condition_variable ready, done;
    bool stopping = false;
    unsigned count, ranges = 0, next = 0, pending = 0;
    void* context;
    detail::RangeFunction run;

    // Late workers need not wake up for a batch the caller has already finished.
    void takeRange(std::unique_lock<std::mutex>& lock)
    {
        const unsigned index = next++;
        const unsigned begin = static_cast<unsigned>(static_cast<size_t>(count) * index / ranges);
        const unsigned end = static_cast<unsigned>(static_cast<size_t>(count) * (index + 1) / ranges);
        lock.unlock();
        run(context, begin, end);
        lock.lock();
        if (--pending == 0)
            done.notify_one();
    }

    void work()
    {
#if defined(_WIN32)
        // Name the threads in profilers when this Windows version supports it.
        using NameThread = HRESULT (WINAPI*)(HANDLE, PCWSTR);
        auto nameThread = reinterpret_cast<NameThread>(
            GetProcAddress(GetModuleHandleW(L"kernel32.dll"), "SetThreadDescription"));
        if (nameThread)
            nameThread(GetCurrentThread(), L"BF2 Simulation");
#endif
        std::unique_lock<std::mutex> lock(mutex);
        for (;;) {
            ready.wait(lock, [this] { return stopping || next < ranges; });
            if (stopping)
                return;
            takeRange(lock);
        }
    }
};

Pool* pool = nullptr;

#if defined(_WIN64)
// [CHOSEN, not recovered] Each image has its own pool variable. Publish only
// the synchronous entry point, keeping the pool and its lifetime in AIDLL.
constexpr char dispatchKey[] = "SimDispatchV1";
#if defined(BF2_IMAGE_AIDLL)
Dispatch aiDispatch = &detail::dispatch;
#endif
#endif

} // namespace

#if defined(_WIN64)
Dispatch sharedDispatch()
{
    const auto* slot = classManager
        ? static_cast<const Dispatch*>(classManager->getSimpleSingleton(dispatchKey)) : nullptr;
    return slot ? *slot : nullptr;
}
#endif

void start()
{
    const unsigned count = workerCount();
    pool = new Pool();
    pool->workers.reserve(count);
    for (unsigned i = 0; i < count; ++i) {
        try {
            pool->workers.emplace_back(&Pool::work, pool);
        } catch (const std::system_error& error) {
            std::fprintf(stderr, "Cannot start additional worker: %s\n", error.what());
            break;
        }
    }
#if defined(_WIN64) && defined(BF2_IMAGE_AIDLL)
    if (!pool->workers.empty())
        classManager->registerSimpleSingleton(dispatchKey, &aiDispatch);
#endif
    std::fprintf(stderr, "Simulation workers: %u (+ main thread)\n", concurrency() - 1);
}

void stop()
{
#if defined(_WIN64) && defined(BF2_IMAGE_AIDLL)
    if (classManager->getSimpleSingleton(dispatchKey) == &aiDispatch)
        classManager->unregisterSimpleSingleton(dispatchKey);
#endif
    {
        std::lock_guard<std::mutex> lock(pool->mutex);
        pool->stopping = true;
    }
    pool->ready.notify_all();
    for (auto& worker : pool->workers)
        worker.join();
    delete pool;
    pool = nullptr;
}

unsigned concurrency()
{
    return pool ? static_cast<unsigned>(pool->workers.size()) + 1 : 1;
}

void detail::dispatch(unsigned count, unsigned grain, void* context, RangeFunction run)
{
    const unsigned ranges = (std::min)(concurrency(), count / grain);
    if (ranges < 2) {
        run(context, 0, count);
        return;
    }

    bf2timing::Scope phase(bf2timing::JobDispatch);
    std::unique_lock<std::mutex> lock(pool->mutex);
    pool->count = count;
    pool->ranges = ranges;
    pool->next = 0;
    pool->pending = ranges;
    pool->context = context;
    pool->run = run;
    for (unsigned i = 1; i < ranges; ++i)
        pool->ready.notify_one();
    phase.next(bf2timing::JobMain);
    while (pool->next < ranges)
        pool->takeRange(lock);
    if (pool->pending)
        phase.next(bf2timing::JobWait);
    pool->done.wait(lock, [] { return !pool->pending; });
}

} // namespace jobs
} // namespace hfe
} // namespace dice
