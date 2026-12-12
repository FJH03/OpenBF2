#ifndef GAME_OBJECTS_GAME_WEAPONMESHCONTACT_H
#define GAME_OBJECTS_GAME_WEAPONMESHCONTACT_H

#include "../../../Physics/CollisionFaceIndex.h"

#include <algorithm>
#include <cmath>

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
    const double b0 = dot(b.p[0], axis), b1 = dot(b.p[1], axis), b2 = dot(b.p[2], axis);
    return (std::max)({a0, a1, a2}) < (std::min)({b0, b1, b2}) ||
           (std::max)({b0, b1, b2}) < (std::min)({a0, a1, a2});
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
        for (int i = 0; i < count; ++i)
        {
            const Vec3& p = input[i];
            const Vec3& q = input[(i+1)%count];
            const double dp = dot(axis, difference(p, b.p[edge]));
            const double dq = dot(axis, difference(q, b.p[edge]));
            if (dp >= 0.) output[size++] = p;
            if ((dp < 0. && dq > 0.) || (dp > 0. && dq < 0.))
                output[size++] = interpolate(p, q, dp / (dp-dq));
        }
        count = size;
    }

    double radiusSq = -1.;
    auto add = [&](const Vec3& p) {
        const Vec3 delta = difference(p, pivot);
        radiusSq = (std::max)(radiusSq, dot(delta, delta));
    };
    const Vec3* polygon = storage[1];
    const double faceEpsilon = 1.e-6 * std::sqrt(dot(normal, normal));
    for (int i = 0; i < count; ++i)
    {
        const Vec3& p = polygon[i];
        const Vec3& q = polygon[(i+1)%count];
        const double dp = dot(normal, difference(p, b.p[0]));
        const double dq = dot(normal, difference(q, b.p[0]));
        if (std::fabs(dp) <= faceEpsilon) add(p);
        if ((dp < 0. && dq > 0.) || (dp > 0. && dq < 0.))
            add(interpolate(p, q, dp / (dp-dq)));
    }
    return radiusSq;
}

// The visitor can stop the search as soon as it finds a blocking contact.
template<class Visitor>
inline bool visitIntersections(ICollisionMesh& moving, const Mat4& movingToObstacle,
                               ICollisionMesh& obstacle, const Visitor& visit)
{
    return meshQuery::visitCandidates(moving, movingToObstacle, obstacle,
        [&](const Triangle& a, const Triangle& b) { return intersect(a, b) && visit(a, b); });
}

} // namespace meshContact

struct MountContact
{
    Vec3 pivot;
    double radiusSq = -1.0;
};

// [CHOSEN, not recovered] Measure the joint's installed overlap on the active col0
// surfaces. The result is reusable for this mesh pair, pivot and neutral pose.
inline MountContact measureMountContact(ICollisionMesh& moving, const Mat4& neutralToObstacle,
                                        ICollisionMesh& obstacle, const Vec3& pivotInMoving)
{
    MountContact mount;
    mount.pivot = pivotInMoving;
    const Vec3 pivot = meshContact::transform(neutralToObstacle, pivotInMoving);
    meshContact::visitIntersections(moving, neutralToObstacle, obstacle,
        [&](const meshContact::Triangle& face, const meshContact::Triangle& target) {
            mount.radiusSq = (std::max)(mount.radiusSq, meshContact::contactRadiusSq(face, target, pivot));
            return false;
        });
    if (mount.radiusSq >= 0.0)
    {
        // Five millimetres allow the faceted bearing to roll across the socket.
        const double radius = std::sqrt(mount.radiusSq) + 0.005;
        mount.radiusSq = radius * radius;
    }
    return mount;
}

// Test contact outside the installed joint region, or any contact without a mount.
// The supplied rigid transform places moving in obstacle space. Both poses stay intact.
inline bool meshesCross(ICollisionMesh& moving, const Mat4& movingToObstacle,
                        ICollisionMesh& obstacle, const MountContact* mount = nullptr)
{
    const bool installed = mount && mount->radiusSq >= 0.0;
    const Vec3 pivot = installed ? meshContact::transform(movingToObstacle, mount->pivot) : Vec3{};
    return meshContact::visitIntersections(moving, movingToObstacle, obstacle,
        [&](const meshContact::Triangle& face, const meshContact::Triangle& target) {
            if (!installed)
                return true;
            const double radiusSq = meshContact::contactRadiusSq(face, target, pivot);
            return radiusSq < 0.0 || radiusSq > mount->radiusSq;
        });
}

} // namespace weaponClearance
} // namespace world
} // namespace hfe
} // namespace dice

#endif
