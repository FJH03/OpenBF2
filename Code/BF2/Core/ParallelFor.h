// [CHOSEN, not recovered] Synchronous batches for CPU work within one simulation step.
#ifndef CORE_PARALLELFOR_H
#define CORE_PARALLELFOR_H

namespace dice {
namespace hfe {
namespace jobs {

// The owner starts and stops workers on the simulation thread, outside any batch.
void start();
void stop();
unsigned concurrency(); // includes the calling thread

namespace detail {
using RangeFunction = void (*)(void*, unsigned, unsigned);
void dispatch(unsigned count, unsigned grain, void* context, RangeFunction run);
}

#if defined(_WIN64)
// Borrow the AI pool for one synchronous batch on the simulation thread.
// Null when the host has no workers. Do not retain this across plugin teardown.
using Dispatch = decltype(&detail::dispatch);
Dispatch sharedDispatch();
#endif

// Call from the simulation thread. Ranges [begin, end) are independent and complete
// before return. The callback may only write its own output and must not submit jobs.
// Grain is the minimum number of items per parallel range.
template<class Function>
void parallelFor(unsigned count, unsigned grain, Function function)
{
    if (count)
        detail::dispatch(count, grain, &function, [](void* context, unsigned begin, unsigned end) {
            (*static_cast<Function*>(context))(begin, end);
        });
}

} // namespace jobs
} // namespace hfe
} // namespace dice
#endif
