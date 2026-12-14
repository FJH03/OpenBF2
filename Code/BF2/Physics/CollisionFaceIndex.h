// [CHOSEN, not recovered] Shared local-space index for triangle-pair queries.
#pragma once

#include "CollisionGeometry.h"
#include "ICollisionMesh.h"

#include <algorithm>
#include <cstdint>
#include <vector>

#if defined(_M_X64) && !defined(_M_ARM64EC)
#include <emmintrin.h>
#endif

namespace dice {
namespace hfe {
namespace world {
namespace meshQuery {

struct Triangle { Vec3 p[3]; };
struct Bounds { Vec3 lo, hi; };

#if defined(_M_X64) && !defined(_M_ARM64EC)
// The x64 baseline covers the three output coordinates in one register.
// Only the affine matrices have four floats per row. Vec3 has no spare lane.
inline Vec3 xyz(__m128 v)
{
    float lanes[4];
    _mm_storeu_ps(lanes, v);
    return {lanes[0], lanes[1], lanes[2]};
}

inline __m128 transformXYZ(const Mat4& m, const Vec3& p)
{
    const __m128 x = _mm_mul_ps(_mm_set1_ps(p.x), _mm_loadu_ps(m.m));
    const __m128 y = _mm_mul_ps(_mm_set1_ps(p.y), _mm_loadu_ps(m.m + 4));
    const __m128 z = _mm_mul_ps(_mm_set1_ps(p.z), _mm_loadu_ps(m.m + 8));
    return _mm_add_ps(_mm_add_ps(_mm_add_ps(x, y), z), _mm_loadu_ps(m.m + 12));
}
#endif

inline Vec3 transform(const Mat4& m, const Vec3& p)
{
#if defined(_M_X64) && !defined(_M_ARM64EC)
    return xyz(transformXYZ(m, p));
#else
    return {p.x*m.m[0] + p.y*m.m[4] + p.z*m.m[8]  + m.m[12],
            p.x*m.m[1] + p.y*m.m[5] + p.z*m.m[9]  + m.m[13],
            p.x*m.m[2] + p.y*m.m[6] + p.z*m.m[10] + m.m[14]};
#endif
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
#if defined(_M_X64) && !defined(_M_ARM64EC)
    const __m128 x = _mm_loadu_ps(m.m), y = _mm_loadu_ps(m.m + 4);
    const __m128 z = _mm_loadu_ps(m.m + 8), t = _mm_loadu_ps(m.m + 12);
    const __m128 x0 = _mm_mul_ps(_mm_set1_ps(box.lo.x), x), x1 = _mm_mul_ps(_mm_set1_ps(box.hi.x), x);
    const __m128 y0 = _mm_mul_ps(_mm_set1_ps(box.lo.y), y), y1 = _mm_mul_ps(_mm_set1_ps(box.hi.y), y);
    const __m128 z0 = _mm_mul_ps(_mm_set1_ps(box.lo.z), z), z1 = _mm_mul_ps(_mm_set1_ps(box.hi.z), z);
    // SSE min/max return the second operand on ties. Preserve the first scalar input.
    const __m128 lo = _mm_add_ps(_mm_min_ps(x1, x0), _mm_min_ps(y1, y0));
    const __m128 hi = _mm_add_ps(_mm_max_ps(x1, x0), _mm_max_ps(y1, y0));
    return {xyz(_mm_add_ps(_mm_add_ps(lo, _mm_min_ps(z1, z0)), t)),
            xyz(_mm_add_ps(_mm_add_ps(hi, _mm_max_ps(z1, z0)), t))};
#else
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
#endif
}

inline bool overlap(const Bounds& a, const Bounds& b)
{
    return a.lo.x <= b.hi.x && b.lo.x <= a.hi.x &&
           a.lo.y <= b.hi.y && b.lo.y <= a.hi.y &&
           a.lo.z <= b.hi.z && b.lo.z <= a.hi.z;
}

// [CHOSEN, not recovered] An intersection must lie in the common box.
// Its farthest corner bounds every possible point on both surfaces.
struct Interior
{
    Vec3 center;
    double radiusSq;

    bool containsOverlap(const Bounds& a, const Bounds& b) const
    {
        if (radiusSq <= 0.0)
            return false;
        auto farthest = [](float lo, float hi, float p) {
            return (std::max)(double(p) - lo, double(hi) - p);
        };
        const double x = farthest((std::max)(a.lo.x,b.lo.x), (std::min)(a.hi.x,b.hi.x), center.x);
        const double y = farthest((std::max)(a.lo.y,b.lo.y), (std::min)(a.hi.y,b.hi.y), center.y);
        const double z = farthest((std::max)(a.lo.z,b.lo.z), (std::min)(a.hi.z,b.hi.z), center.z);
        return x*x + y*y + z*z < radiusSq;
    }
};

inline Triangle triangle(const CollisionFace& face, const Vec3* vertices)
{
    return {{vertices[static_cast<unsigned short>(face.v0)],
             vertices[static_cast<unsigned short>(face.v1)],
             vertices[static_cast<unsigned short>(face.v2)]}};
}

// The left child follows its parent. Leaves cover disjoint ranges of faces.
struct FaceIndex
{
    struct Face { Triangle triangle; Bounds box; };
    struct Node {
        Bounds box;
        int first, count, right;
    };
    // A rebuilt layer can occupy the same address as the previous geometry.
    std::uint64_t id;
    std::vector<Face> faces;
    std::vector<Node> nodes;

    explicit FaceIndex(ICollisionMesh& mesh);
    int build(int first, int count);
};

// The selected layer owns the bounds, shared by every instance of this geometry.
const FaceIndex& indexFor(ICollisionMesh& mesh, const LocalBoundingBox& layer);

// A moving branch can meet many target branches. Reuse its transformed
// boxes and faces only within this traversal, including for nested queries.
struct TransformedGeometry
{
    static constexpr int slots = 32;
    int tags[slots] = {};
    FaceIndex::Face faces[slots];
    int nodeTags[slots] = {};
    Bounds boxes[slots];

    // Return by value. Descendants can reuse a slot before the sibling is visited.
    Bounds nodeBox(const FaceIndex& moving, int index, const Mat4& matrix)
    {
        const int slot = index % slots;
        if (nodeTags[slot] != index + 1)
        {
            nodeTags[slot] = index + 1;
            boxes[slot] = bounds(moving.nodes[index].box, matrix);
        }
        return boxes[slot];
    }

    const FaceIndex::Face& get(const FaceIndex& moving, int index, const Mat4& matrix)
    {
        const int slot = index % slots;
        if (tags[slot] != index + 1)
        {
            tags[slot] = index + 1;
            auto& face = faces[slot];
            const Triangle& local = moving.faces[index].triangle;
#if defined(_M_X64) && !defined(_M_ARM64EC)
            const __m128 a = transformXYZ(matrix, local.p[0]);
            const __m128 b = transformXYZ(matrix, local.p[1]);
            const __m128 c = transformXYZ(matrix, local.p[2]);
            face.triangle = {{xyz(a), xyz(b), xyz(c)}};
            face.box = {xyz(_mm_min_ps(c, _mm_min_ps(b, a))), xyz(_mm_max_ps(c, _mm_max_ps(b, a)))};
#else
            face.triangle = {{transform(matrix, local.p[0]), transform(matrix, local.p[1]), transform(matrix, local.p[2])}};
            face.box = bounds(face.triangle);
#endif
        }
        return faces[slot];
    }
};

template<class Visitor>
struct PairQuery
{
    const FaceIndex& moving;
    const FaceIndex& target;
    const Mat4& matrix;
    const Bounds& movingBox;
    const Interior& interior;
    const Visitor& visit;
    TransformedGeometry& transformed;

    bool walk(int a, int b, const Bounds& box) const
    {
        const auto& left = moving.nodes[a];
        const auto& right = target.nodes[b];
        if (!overlap(box, right.box) || interior.containsOverlap(box, right.box))
            return false;

        // Descend the larger range first. Reuse the transformed bounds when
        // splitting the target, which is already in the comparison space.
        if (left.right && (!right.right || left.count >= right.count))
            return walk(a + 1, b, transformed.nodeBox(moving, a + 1, matrix)) ||
                   walk(left.right, b, transformed.nodeBox(moving, left.right, matrix));
        if (right.right)
            return walk(a, b + 1, box) || walk(a, right.right, box);

        for (int i = left.first; i < left.first + left.count; ++i)
        {
            const auto& face = transformed.get(moving, i, matrix);
            if (!overlap(face.box, right.box))
                continue;
            for (int j = right.first; j < right.first + right.count; ++j)
            {
                const auto& other = target.faces[j];
                if (overlap(face.box, other.box) && overlap(movingBox, other.box) &&
                    !interior.containsOverlap(face.box, other.box) &&
                    visit(face.triangle, other.triangle))
                    return true;
            }
        }
        return false;
    }
};

// Resolve the active col0 layers before looking up any derived results.
// Only overlapping layers need an index.
struct LayerPair
{
    const FaceIndex* moving;
    const FaceIndex* target;
    Bounds local, other;

    bool resolve(ICollisionMesh& a, const Mat4& matrix, ICollisionMesh& b, Bounds& box)
    {
        if (!a.hasLod(0) || !b.hasLod(0))
            return false;
        const auto& left = *a.getBoundingBox(0);
        const auto& right = *b.getBoundingBox(0);
        local = {left.m_min, left.m_max};
        other = {right.m_min, right.m_max};
        box = bounds(local, matrix);
        if (!overlap(box, other))
            return false;
        moving = &indexFor(a, left);
        target = &indexFor(b, right);
        return !moving->nodes.empty() && !target->nodes.empty();
    }

    // Both layers must remain loaded and unchanged throughout the query.
    template<class Visitor>
    bool visitCandidates(const Mat4& matrix, const Bounds& box, const Interior& interior,
                         const Visitor& visit) const
    {
        TransformedGeometry transformed;
        const PairQuery<Visitor> query{*moving, *target, matrix, box, interior, visit, transformed};
        return query.walk(0, 0, box);
    }
};

} // namespace meshQuery
} // namespace world
} // namespace hfe
} // namespace dice
