// [CHOSEN, not recovered] Shared local-space index for triangle-pair queries.
#pragma once

#include "CollisionGeometry.h"
#include "ICollisionMesh.h"

#include <algorithm>
#include <vector>

namespace dice {
namespace hfe {
namespace world {
namespace meshQuery {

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

inline Bounds bounds(const Bounds& box, const Mat4& m)
{
    // Each output axis reaches its extrema at corners selected by the signs
    // of its three coefficients. Keep the same addition order as transform().
    auto extent = [&](int i, float& lo, float& hi) {
        const float x0 = box.lo.x * m.m[i],     x1 = box.hi.x * m.m[i];
        const float y0 = box.lo.y * m.m[i + 4], y1 = box.hi.y * m.m[i + 4];
        const float z0 = box.lo.z * m.m[i + 8], z1 = box.hi.z * m.m[i + 8];
        lo = (std::min)(x0,x1) + (std::min)(y0,y1) + (std::min)(z0,z1) + m.m[i + 12];
        hi = (std::max)(x0,x1) + (std::max)(y0,y1) + (std::max)(z0,z1) + m.m[i + 12];
    };
    Bounds result;
    extent(0, result.lo.x, result.hi.x);
    extent(1, result.lo.y, result.hi.y);
    extent(2, result.lo.z, result.hi.z);
    return result;
}

inline bool overlap(const Bounds& a, const Bounds& b)
{
    return a.lo.x <= b.hi.x && b.lo.x <= a.hi.x &&
           a.lo.y <= b.hi.y && b.lo.y <= a.hi.y &&
           a.lo.z <= b.hi.z && b.lo.z <= a.hi.z;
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

// The left child follows its parent. Leaves cover disjoint ranges of faces.
struct FaceIndex
{
    struct Face { Triangle triangle; Bounds box; };
    struct Node {
        Bounds box;
        int first, count, right;
    };
    std::vector<Face> faces;
    std::vector<Node> nodes;

    explicit FaceIndex(ICollisionMesh& mesh);
    int build(int first, int count);
};

// The selected layer owns the bounds, shared by every instance of this geometry.
const FaceIndex& indexFor(ICollisionMesh& mesh, const LocalBoundingBox& layer);

template<class Visitor>
struct PairQuery
{
    const FaceIndex& moving;
    const FaceIndex& target;
    const Mat4& matrix;
    const Bounds& movingBox;
    const Visitor& visit;

    bool walk(int a, int b, const Bounds& box) const
    {
        const auto& left = moving.nodes[a];
        const auto& right = target.nodes[b];
        if (!overlap(box, right.box))
            return false;

        // Descend the larger range first. Reuse the transformed bounds when
        // splitting the target, which is already in the comparison space.
        if (left.right && (!right.right || left.count >= right.count))
            return walk(a + 1, b, bounds(moving.nodes[a + 1].box, matrix)) ||
                   walk(left.right, b, bounds(moving.nodes[left.right].box, matrix));
        if (right.right)
            return walk(a, b + 1, box) || walk(a, right.right, box);

        for (int i = left.first; i < left.first + left.count; ++i)
        {
            const Triangle face = inFrame(moving.faces[i].triangle, matrix);
            const Bounds faceBox = bounds(face);
            if (!overlap(faceBox, right.box))
                continue;
            for (int j = right.first; j < right.first + right.count; ++j)
            {
                const auto& other = target.faces[j];
                if (overlap(faceBox, other.box) && overlap(movingBox, other.box) &&
                    visit(face, other.triangle))
                    return true;
            }
        }
        return false;
    }
};

// Visit overlapping col0 triangle boxes in spatial order, stopping on true.
// Both geometries must remain loaded and unchanged throughout the query.
template<class Visitor>
inline bool visitCandidates(ICollisionMesh& moving, const Mat4& matrix,
                            ICollisionMesh& target, const Visitor& visit)
{
    if (!moving.hasLod(0) || !target.hasLod(0))
        return false;
    const auto& local = *moving.getBoundingBox(0);
    const Bounds box = bounds({local.m_min, local.m_max}, matrix);
    const auto& other = *target.getBoundingBox(0);
    if (!overlap(box, {other.m_min, other.m_max}))
        return false;

    const FaceIndex& a = indexFor(moving, local);
    const FaceIndex& b = indexFor(target, other);
    if (a.nodes.empty() || b.nodes.empty())
        return false;
    const PairQuery<Visitor> query{a, b, matrix, box, visit};
    return query.walk(0, 0, box);
}

} // namespace meshQuery
} // namespace world
} // namespace hfe
} // namespace dice
