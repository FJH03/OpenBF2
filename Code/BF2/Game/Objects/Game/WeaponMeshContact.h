#ifndef GAME_OBJECTS_GAME_WEAPONMESHCONTACT_H
#define GAME_OBJECTS_GAME_WEAPONMESHCONTACT_H

#include "../../../Physics/CollisionGeometry.h"
#include "../../../Physics/ICollisionMesh.h"

#include <algorithm>
#include <cmath>
#include <vector>

namespace dice {
namespace hfe {
namespace world {
namespace weaponClearance {
namespace meshContact {

struct Triangle { Vec3 p[3]; };
struct Bounds { Vec3 lo, hi; };

inline Vec3 transform(const Mat4& m, const Vec3& p)
{
    return {p.x*m.m[0] + p.y*m.m[4] + p.z*m.m[8]  + m.m[12],
            p.x*m.m[1] + p.y*m.m[5] + p.z*m.m[9]  + m.m[13],
            p.x*m.m[2] + p.y*m.m[6] + p.z*m.m[10] + m.m[14]};
}

inline void include(Bounds& b, const Vec3& p)
{
    b.lo.x = (std::min)(b.lo.x, p.x); b.hi.x = (std::max)(b.hi.x, p.x);
    b.lo.y = (std::min)(b.lo.y, p.y); b.hi.y = (std::max)(b.hi.y, p.y);
    b.lo.z = (std::min)(b.lo.z, p.z); b.hi.z = (std::max)(b.hi.z, p.z);
}

inline Bounds bounds(const Triangle& t)
{
    Bounds b = {t.p[0], t.p[0]};
    include(b, t.p[1]);
    include(b, t.p[2]);
    return b;
}

inline Bounds bounds(const LocalBoundingBox& box, const Mat4& m)
{
    const Vec3 p = transform(m, box.m_min);
    Bounds result = {p, p};
    for (int i = 1; i < 8; ++i)
    {
        const Vec3 corner = {i & 1 ? box.m_max.x : box.m_min.x,
                             i & 2 ? box.m_max.y : box.m_min.y,
                             i & 4 ? box.m_max.z : box.m_min.z};
        include(result, transform(m, corner));
    }
    return result;
}

inline bool overlap(const Bounds& a, const Bounds& b)
{
    return a.lo.x <= b.hi.x && b.lo.x <= a.hi.x &&
           a.lo.y <= b.hi.y && b.lo.y <= a.hi.y &&
           a.lo.z <= b.hi.z && b.lo.z <= a.hi.z;
}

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

inline Triangle triangle(const CollisionFace& face, const Vec3* vertices)
{
    return {{vertices[static_cast<unsigned short>(face.v0)],
             vertices[static_cast<unsigned short>(face.v1)],
             vertices[static_cast<unsigned short>(face.v2)]}};
}

inline Triangle inFrame(const Triangle& local, const Mat4& m)
{
    return {{transform(m, local.p[0]), transform(m, local.p[1]), transform(m, local.p[2])}};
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
    if (!moving.hasLod(0) || !obstacle.hasLod(0))
        return false;
    const Bounds movingBox = bounds(*moving.getBoundingBox(0), movingToObstacle);
    const LocalBoundingBox& obstacleBox = *obstacle.getBoundingBox(0);
    if (!overlap(movingBox, {obstacleBox.m_min, obstacleBox.m_max}))
        return false;

    struct Candidate { Triangle face; Bounds box; };
    std::vector<Candidate> candidates;
    const auto* obstacleFaces = static_cast<const CollisionFace*>(obstacle.getFaceVector(0));
    const auto* obstacleVertices = static_cast<const Vec3*>(obstacle.getVertexVector(0));
    const int obstacleCount = obstacle.getFaceCount(0);
    for (int i = 0; i < obstacleCount; ++i)
    {
        const Triangle face = triangle(obstacleFaces[i], obstacleVertices);
        const Bounds box = bounds(face);
        if (overlap(movingBox, box))
            candidates.push_back({face, box});
    }
    if (candidates.empty())
        return false;

    const auto* movingFaces = static_cast<const CollisionFace*>(moving.getFaceVector(0));
    const auto* movingVertices = static_cast<const Vec3*>(moving.getVertexVector(0));
    const int movingCount = moving.getFaceCount(0);
    for (int i = 0; i < movingCount; ++i)
    {
        const Triangle local = triangle(movingFaces[i], movingVertices);
        const Triangle face = inFrame(local, movingToObstacle);
        const Bounds box = bounds(face);
        for (const Candidate& target : candidates)
        {
            if (overlap(box, target.box) && intersect(face, target.face) && visit(face, target.face))
                return true;
        }
    }
    return false;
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
