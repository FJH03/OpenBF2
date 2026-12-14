#ifndef GAME_OBJECTS_GAME_WEAPONMESHCONTACT_H
#define GAME_OBJECTS_GAME_WEAPONMESHCONTACT_H

#include "../../../Physics/CollisionFaceIndex.h"
#if defined(_WIN64)
#include "../../../Core/ParallelFor.h"
#include <cstdio>
#include <cstdlib>
#endif

#include <algorithm>
#include <cmath>
#include <cstring>

namespace dice {
namespace hfe {
namespace world {
namespace weaponClearance {
namespace meshContact {

using meshQuery::Triangle;
using meshQuery::transform;

inline Vec3 difference(const Vec3& a, const Vec3& b)
{
    return {a.x-b.x, a.y-b.y, a.z-b.z};
}

inline Vec3 cross(const Vec3& a, const Vec3& b)
{
    return {a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x};
}

inline double dot(const Vec3& a, const Vec3& b)
{
    return double(a.x)*b.x + double(a.y)*b.y + double(a.z)*b.z;
}

inline bool separated(const Triangle& a, const Triangle& b, const Vec3& axis)
{
    const double a0 = dot(a.p[0], axis), a1 = dot(a.p[1], axis), a2 = dot(a.p[2], axis);
    const double b0 = dot(b.p[0], axis);
    // All three projections must lie strictly on the same side of A.
    const double lo = (std::min)((std::min)(a0, a1), a2);
    if (b0 < lo)
        return dot(b.p[1], axis) < lo && dot(b.p[2], axis) < lo;
    const double hi = (std::max)((std::max)(a0, a1), a2);
    return b0 > hi && dot(b.p[1], axis) > hi && dot(b.p[2], axis) > hi;
}

inline bool intersect(const Triangle& a, const Triangle& b)
{
    Vec3 ea[3], eb[3];
    for (int i = 0; i < 3; ++i)
    {
        ea[i] = difference(a.p[(i+1)%3], a.p[i]);
        eb[i] = difference(b.p[(i+1)%3], b.p[i]);
    }
    const Vec3 na = cross(ea[0], ea[1]), nb = cross(eb[0], eb[1]);
    if (dot(na, na) == 0.0 || dot(nb, nb) == 0.0 || separated(a, b, na) || separated(a, b, nb))
        return false;
    for (int i = 0; i < 3; ++i)
    {
        // The in-plane edge normals also separate disjoint coplanar triangles.
        if (separated(a, b, cross(na, ea[i])) || separated(a, b, cross(nb, eb[i])))
            return false;
        for (const Vec3& edge : eb)
            if (separated(a, b, cross(ea[i], edge)))
                return false;
    }
    return true;
}

inline Vec3 interpolate(const Vec3& a, const Vec3& b, double t)
{
    return {float(a.x + (b.x-a.x)*t), float(a.y + (b.y-a.y)*t), float(a.z + (b.z-a.z)*t)};
}

// Greatest distance from the pivot to the common points of two triangle surfaces.
// Clip a to b's three inward edge planes, then intersect that polygon with b's plane.
inline double contactRadiusSq(const Triangle& a, const Triangle& b, const Vec3& pivot)
{
    const Vec3 normal = cross(difference(b.p[1], b.p[0]), difference(b.p[2], b.p[0]));
    Vec3 storage[2][8];
    std::copy(a.p, a.p + 3, storage[0]);
    int count = 3;
    for (int edge = 0; edge < 3 && count; ++edge)
    {
        const Vec3 axis = cross(normal, difference(b.p[(edge+1)%3], b.p[edge]));
        const Vec3* input = storage[edge%2];
        Vec3* output = storage[(edge+1)%2];
        int size = 0;
        const double first = dot(axis, difference(input[0], b.p[edge]));
        double dp = first;
        for (int i = 0; i < count; ++i)
        {
            const Vec3& p = input[i];
            const Vec3& q = input[i + 1 == count ? 0 : i + 1];
            const double dq = i + 1 == count ? first : dot(axis, difference(q, b.p[edge]));
            if (dp >= 0.) output[size++] = p;
            if ((dp < 0. && dq > 0.) || (dp > 0. && dq < 0.))
                output[size++] = interpolate(p, q, dp / (dp-dq));
            dp = dq;
        }
        count = size;
    }

    if (!count)
        return -1.;
    double radiusSq = -1.;
    auto add = [&](const Vec3& p) {
        const Vec3 delta = difference(p, pivot);
        radiusSq = (std::max)(radiusSq, dot(delta, delta));
    };
    const Vec3* polygon = storage[1];
    const double faceEpsilon = 1.e-6 * std::sqrt(dot(normal, normal));
    const double first = dot(normal, difference(polygon[0], b.p[0]));
    double dp = first;
    for (int i = 0; i < count; ++i)
    {
        const Vec3& p = polygon[i];
        const Vec3& q = polygon[i + 1 == count ? 0 : i + 1];
        const double dq = i + 1 == count ? first : dot(normal, difference(q, b.p[0]));
        if (std::fabs(dp) <= faceEpsilon) add(p);
        if ((dp < 0. && dq > 0.) || (dp > 0. && dq < 0.))
            add(interpolate(p, q, dp / (dp-dq)));
        dp = dq;
    }
    return radiusSq;
}

#if defined(_WIN64)
// [CHOSEN, not recovered] Keep moving triangles by value because the traversal
// reuses its transform slots. Target triangles belong to the immutable index.
struct ContactBatch
{
    static constexpr unsigned grain = 128;
    static constexpr unsigned capacity = 8 * grain;
    struct Test
    {
        Triangle face;
        const Triangle* target;
        double distanceSq;
        bool hit;
    };

    Test tests[capacity];
    Vec3 center;

    void run(jobs::Dispatch dispatch, unsigned count, const Vec3& pivot)
    {
        center = pivot;
        dispatch(count, grain, this, calculate);
        static bool report = std::getenv("BF2_MODULE_TRACE") != nullptr;
        if (report)
        {
            std::fprintf(stderr, "[BF2_MODULE_TRACE] First parallel mesh batch: %u triangle pairs\n", count);
            std::fflush(stderr);
            report = false;
        }
    }

    static void calculate(void* context, unsigned begin, unsigned end)
    {
        auto& batch = *static_cast<ContactBatch*>(context);
        for (unsigned i = begin; i < end; ++i)
        {
            auto& test = batch.tests[i];
            test.hit = intersect(test.face, *test.target);
            if (test.hit)
                test.distanceSq = contactRadiusSq(test.face, *test.target, batch.center);
        }
    }
};
#endif

// A query that can still discover its installed region must stay serial:
// the first contact changes the bounds used to filter all subsequent pairs.
template<class Visitor>
inline bool visitIntersections(const meshQuery::LayerPair& layers, const Mat4& matrix,
                               const meshQuery::Bounds& box, const meshQuery::Interior& interior,
                               bool fixedRegion, const Visitor& visit)
{
    auto single = [&](const Triangle& a, const Triangle& b) {
        return intersect(a, b) && visit(a, b, contactRadiusSq(a, b, interior.center));
    };
#if defined(_WIN64)
    // Handle the first candidates directly. Small searches and early hits
    // neither look up the pool nor copy triangles into the batch.
    unsigned remaining = fixedRegion ? 192 : 0;
    jobs::Dispatch dispatch = nullptr;
    unsigned count = 0;
    // Only the simulation thread submits work. A fixed-region visitor never
    // starts another query, and dispatch joins before any slot is reused.
    static ContactBatch batch;
    auto flush = [&]() {
        if (count >= 2 * ContactBatch::grain)
        {
            batch.run(dispatch, count, interior.center);
            for (unsigned i = 0; i < count; ++i)
            {
                const auto& t = batch.tests[i];
                if (t.hit && visit(t.face, *t.target, t.distanceSq)) return true;
            }
        }
        else
        {
            for (unsigned i = 0; i < count; ++i)
                if (single(batch.tests[i].face, *batch.tests[i].target)) return true;
        }
        count = 0;
        return false;
    };
    const bool hit = layers.visitCandidates(matrix, box, interior, [&](const Triangle& a, const Triangle& b) {
        if (!dispatch)
        {
            if (single(a, b)) return true;
            if (remaining && --remaining == 0)
                dispatch = jobs::sharedDispatch();
            return false;
        }
        auto& test = batch.tests[count++];
        test.face = a;
        test.target = &b;
        return count == ContactBatch::capacity && flush();
    });
    return hit || (count && flush());
#else
    return layers.visitCandidates(matrix, box, interior, single);
#endif
}

} // namespace meshContact

// [CHOSEN, not recovered] Measure the joint's installed overlap on the active col0
// surfaces. The result is reusable for this mesh pair, pivot and neutral pose.
inline double measureMountContact(const meshQuery::LayerPair& layers, const Mat4& neutral,
                                  const Vec3& pivotInMoving)
{
    const auto box = meshQuery::bounds(layers.local, neutral);
    if (!meshQuery::overlap(box, layers.other))
        return -1.0;
    double radiusSq = -1.0;
    const Vec3 pivot = meshContact::transform(neutral, pivotInMoving);
    meshContact::visitIntersections(layers, neutral, box, {pivot, -1.0}, true,
        [&](const meshContact::Triangle&, const meshContact::Triangle&, double distanceSq) {
            radiusSq = (std::max)(radiusSq, distanceSq);
            return false;
        });
    return radiusSq;
}

// [CHOSEN, not recovered] Main-thread cache shared by identical installations.
// Keep only values, never pointers into a vehicle or an unloaded collision layer.
struct MountContact
{
    std::uint64_t movingId, targetId;
    Mat4 neutral;
    Vec3 pivot;
    bool measured;
    double interiorSq;
    double radiusSq;
    struct Pose { Mat4 matrix; bool blocked; };
    static constexpr unsigned capacity = 16;
    Pose poses[capacity];
    unsigned count, next;

    static MountContact& lookup(const meshQuery::LayerPair& layers, const Mat4& rest, const Vec3& origin)
    {
        struct Bucket { MountContact entries[4]; unsigned next; };
        static Bucket cache[64] = {};
        const auto a = layers.moving->id, b = layers.target->id;
        Bucket& bucket = cache[(a * 31 + b) % 64];
        for (auto& entry : bucket.entries)
            if (entry.movingId == a && entry.targetId == b &&
                std::memcmp(entry.neutral.m, rest.m, sizeof(rest.m)) == 0 &&
                entry.pivot.x == origin.x && entry.pivot.y == origin.y && entry.pivot.z == origin.z)
                return entry;

        auto& entry = bucket.entries[bucket.next++ % 4];
        entry.movingId = a;
        entry.targetId = b;
        entry.neutral = rest;
        entry.pivot = origin;
        entry.measured = false;
        entry.interiorSq = -1.0;
        entry.count = entry.next = 0;
        return entry;
    }

    bool blocks(const meshQuery::LayerPair& layers, const Mat4& matrix, const meshQuery::Bounds& box)
    {
        for (unsigned i = 0; i < count; ++i)
            if (std::memcmp(poses[i].matrix.m, matrix.m, sizeof(matrix.m)) == 0)
                return poses[i].blocked;

        meshQuery::Interior interior{meshContact::transform(matrix, pivot), interiorSq};
        const bool blocked = meshContact::visitIntersections(layers, matrix, box, interior, measured,
            [&](const meshContact::Triangle& face, const meshContact::Triangle& target, double distanceSq) {
                // Measure only on first contact, then resume this traversal at the same face.
                if (!measured)
                {
                    interiorSq = measureMountContact(layers, neutral, pivot);
                    measured = true;
                    if (interiorSq >= 0.0)
                    {
                        // Prune strictly inside the measured region. Leave the entire
                        // five millimetre rolling allowance to the precise contact test.
                        interior.radiusSq = interiorSq;
                        const double radius = std::sqrt(interiorSq) + 0.005;
                        radiusSq = radius * radius;
                        if (interior.containsOverlap(meshQuery::bounds(face), meshQuery::bounds(target)))
                            return false;
                    }
                }
                if (interiorSq < 0.0)
                    return true;
                return distanceSq < 0.0 || distanceSq > radiusSq;
            });
        poses[next] = {matrix, blocked};
        next = (next + 1) % capacity;
        if (count < capacity) ++count;
        return blocked;
    }
};

} // namespace weaponClearance
} // namespace world
} // namespace hfe
} // namespace dice

#endif
