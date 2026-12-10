#ifndef GAME_OBJECTS_GAME_VEHICLEWEAPONROTATION_H
#define GAME_OBJECTS_GAME_VEHICLEWEAPONROTATION_H

#include "VehicleWeaponClearance.h"
#include "../../ModFeatures.h"
#include "../../../IO/Network/NetworkManager.h"
#include <cmath>
#include <memory>

namespace dice { namespace hfe { namespace world { namespace weaponClearance {

using RotationMatrix = Mat4 (*)(RotationalBundle&, const Vec3&);

// Find the gun sharing a separately articulated sight's controls in this seat.
inline RotationalBundle* matchingGun(IObject& node, io::NetworkManager::OBJECTINFO& sight)
{
    if (node.queryInterface(IID_IPlayerControlObject))
        return nullptr;
    if (isJoint(node))
    {
        io::NetworkManager::OBJECTINFO possibleGun = {node.getTemplate()->getClassID(), &node};
        if (io::networkManager->compareProperties(possibleGun, sight) && containsInterface(node, IID_IWeaponObject))
            return static_cast<RotationalBundle*>(&node);
    }
    for (IObject* child = node.getChild(); child; child = child->getSibling())
        if (auto* gun = matchingGun(*child, sight))
            return gun;
    return nullptr;
}

inline RotationalBundle* weaponJoint(RotationalBundle& joint)
{
    if (containsInterface(joint, IID_IWeaponObject))
        return &joint;
    const auto& t = jointTemplate(joint);
    if ((t.getInputToPitch() == io::PINone && t.getInputToYaw() == io::PINone)
        || !io::networkManager)
        return nullptr;

    io::NetworkManager::OBJECTINFO sight = {joint.getTemplate()->getClassID(), &joint};
    IObject* branch = &joint;
    for (IObject* parent = branch->getParent(); parent; parent = parent->getParent())
    {
        for (IObject* sibling = parent->getChild(); sibling; sibling = sibling->getSibling())
            if (sibling != branch)
                if (auto* gun = matchingGun(*sibling, sight))
                    return gun;
        if (parent->queryInterface(IID_IPlayerControlObject))
            break;
        branch = parent;
    }
    return nullptr;
}

// Sweep from the applied pose. A wrap from +179 to -179 covers two degrees.
inline Vec3 appliedAngles(RotationalBundle& joint)
{
    const Mat4 rotation = compose(joint.getRelativeTransformation(), inverse(*joint.getBundleTransformation()));
    Vec3 angles;
    getRotationZXY(rotation, angles.z, angles.y, angles.x);
    return {-angles.x, -angles.y, -angles.z};
}

inline float angleDistance(const Vec3& delta)
{
    return (std::max)({std::fabs(delta.x), std::fabs(delta.y), std::fabs(delta.z)});
}

inline float travel(float end, float start, float minAngle, float maxAngle)
{
    float delta = std::remainder(end - start, 360.f);
    // A finite arc must be swept through its permitted side, including on a large network update.
    if (minAngle < maxAngle && end >= minAngle && end <= maxAngle)
    {
        const float previous = end - delta;
        if (previous > maxAngle + .001f && previous - 360.f >= minAngle - .001f) delta += 360.f;
        if (previous < minAngle - .001f && previous + 360.f <= maxAngle + .001f) delta -= 360.f;
    }
    return delta;
}

inline Vec3 travel(const Vec3& end, const Vec3& start, const RotationalBundleTemplate& t)
{
    return {travel(end.x, start.x, t.m_minRotation.x, t.m_maxRotation.x),
            travel(end.y, start.y, t.m_minRotation.y, t.m_maxRotation.y),
            travel(end.z, start.z, t.m_minRotation.z, t.m_maxRotation.z)};
}

inline float limitedAngle(float value, float minAngle, float maxAngle)
{
    return minAngle == 0.f && maxAngle == 0.f ? std::remainder(value, 360.f) : value;
}

using CommitPitch = void (*)(RotationalBundle&, float);
using PressingDown = bool (*)(const RotationalBundle&);

inline RotationalBundle* elevationJoint(IObject* part, RotationalBundle& traverse)
{
    RotationalBundle* elevation = nullptr;
    for (; part; part = part->getParent())
    {
        if (!elevation && isJoint(*part))
        {
            const auto& t = jointTemplate(*part);
            if (t.getInputToPitch() != io::PINone && t.m_maxSpeed.y != 0.f && t.m_minRotation.y < t.m_maxRotation.y)
                elevation = static_cast<RotationalBundle*>(part);
        }
        if (part == &traverse) return elevation;
        if (part->queryInterface(IID_IPlayerControlObject)) return nullptr;
    }
    return nullptr;
}

inline void setLinkedSights(IObject& node, RotationalBundle& gun, float pitch, CommitPitch commit)
{
    if (&node == &gun || node.queryInterface(IID_IPlayerControlObject))
        return;
    if (isJoint(node))
    {
        auto& sight = *static_cast<RotationalBundle*>(&node);
        if (weaponJoint(sight) == &gun)
        {
            commit(sight, pitch);
            return;
        }
    }
    for (IObject* child = node.getChild(); child; child = child->getSibling())
        setLinkedSights(*child, gun, pitch, commit);
}

// Narrow a clear/blocked bracket to the pose on the clear side of the surface.
template<class Hit>
inline float contactAngle(float clear, float blocked, Hit hit)
{
    while (std::fabs(clear - blocked) > .005f)
    {
        const float mid = (clear + blocked) * .5f;
        if (hit(mid)) blocked = mid;
        else clear = mid;
    }
    return clear;
}

struct Elevation
{
    RotationalBundle* axis;
    Vec3 start;
    float pitch;
    float previous;
    bool riding = false;
    bool lifted = false;
    float requested;
    struct Piece { size_t index; Mat4 toAxis; };
    std::vector<Piece> pieces;
    Mat4 parentToTraverse = Mat4::getIdentity();
    std::unique_ptr<WeaponClearance> clearance;

    explicit Elevation(RotationalBundle* gun)
        : axis(gun), start(appliedAngles(*gun)), pitch(start.y), previous(pitch), requested(pitch) {}
};

// Solve both joints in local space. Only the final, reachable pitches are published.
class DeckTraverse
{
public:
    DeckTraverse(RotationalBundle& turret, WeaponClearance& hull, RotationMatrix matrix,
                 PressingDown down, bool traversing)
        : m_turret(turret), m_hull(hull), m_matrix(matrix), m_down(down)
    {
        if (!traversing)
            return;
        for (size_t i = 0; i < hull.moving.size(); ++i)
        {
            IObject* part = hull.moving[i].object;
            RotationalBundle* axis = elevationJoint(part, turret);
            if (!axis) continue;
            auto it = std::find_if(m_axes.begin(), m_axes.end(), [axis](const Elevation& e) { return e.axis == axis; });
            if (it == m_axes.end())
            {
                m_axes.emplace_back(axis);
                it = m_axes.end() - 1;
                if (axis != &turret)
                    it->parentToTraverse = toAncestor(axis->getParent(), &turret, false);
            }
            it->pieces.push_back({i, toAncestor(part, axis, false)});
        }
    }

    Mat4 pose(Vec3 angles) const
    {
        for (const auto& e : m_axes)
            if (e.axis == &m_turret)
                angles.y = mechanicalPitch(e, angles.y + (e.pitch - e.requested));
        return m_matrix(m_turret, angles);
    }

    bool advance(const Vec3& from, const Vec3& to, bool first)
    {
        for (auto& e : m_axes)
        {
            e.previous = e.pitch;
            e.lifted = false;
            if (first && m_down(*e.axis))
            {
                const float pitch = mechanicalPitch(e, e.pitch);
                const float below = (std::min)(jointTemplate(*e.axis).m_maxRotation.y, pitch + .05f);
                e.riding = below > pitch && hit(e, below, from);
            }
            if (e.axis == &m_turret)
            {
                // Retain the correction across substeps. Geometry tests and publication clamp the pose.
                e.pitch = to.y + (e.pitch - e.requested);
                e.requested = to.y;
            }
        }
        int index = m_hull.hit(pose(to));
        while (index >= 0)
        {
            auto* axis = elevationJoint(m_hull.moving[index].object, m_turret);
            auto e = std::find_if(m_axes.begin(), m_axes.end(), [axis](const Elevation& v) { return v.axis == axis; });
            if (e == m_axes.end() || e->lifted || !raise(*e, from, to))
            {
                for (auto& v : m_axes)
                {
                    place(v, v.previous);
                    if (v.axis == &m_turret) v.requested = from.y;
                }
                return false;
            }
            e->lifted = true;
            e->riding = m_down(*e->axis);
            index = m_hull.hit(pose(to));
        }
        for (auto& e : m_axes)
        {
            if (!e.riding || e.lifted) continue;
            // Follow a falling deck only under downward input, at the mount's own rate.
            const auto& t = jointTemplate(*e.axis);
            const float traverseRate = std::fabs(jointTemplate(m_turret).m_maxSpeed.x);
            if (traverseRate == 0.f) continue;
            const float drop = std::fabs(to.x - from.x) * std::fabs(t.m_maxSpeed.y) / traverseRate;
            const float pitch = mechanicalPitch(e, e.pitch);
            const float goal = (std::min)(t.m_maxRotation.y, pitch + drop);
            auto touches = [&](float p) { return hit(e, p, to); };
            float clear = pitch;
            while (clear < goal)
            {
                const float next = (std::min)(clear + .5f, goal);
                if (touches(next)) { clear = contactAngle(clear, next, touches); break; }
                clear = next;
            }
            if (clear != pitch)
                place(e, clear);
        }
        return true;
    }

    Vec3 finish(Vec3 angles, CommitPitch commit)
    {
        for (auto& e : m_axes)
        {
            float pitch = e.pitch;
            if (e.axis == &m_turret)
            {
                angles.y = mechanicalPitch(e, angles.y + (e.pitch - e.requested));
                pitch = angles.y;
            }
            if (std::fabs(e.start.y - pitch) < .00001f) continue;
            if (e.axis != &m_turret)
                commit(*e.axis, pitch);
            // A separate sight may hang beside the gun, or beside one of its parent joints.
            IObject* branch = e.axis;
            for (IObject* parent = branch->getParent(); parent; parent = parent->getParent())
            {
                for (IObject* child = parent->getChild(); child; child = child->getSibling())
                    if (child != branch) setLinkedSights(*child, *e.axis, pitch, commit);
                if (parent->queryInterface(IID_IPlayerControlObject)) break;
                branch = parent;
            }
        }
        return angles;
    }

private:
    float mechanicalPitch(const Elevation& e, float pitch) const
    {
        if (e.axis != &m_turret)
            return pitch;
        const auto& t = jointTemplate(m_turret);
        return (std::max)(t.m_minRotation.y, (std::min)(pitch, t.m_maxRotation.y));
    }

    bool hit(Elevation& e, float pitch, Vec3 traverse)
    {
        if (e.axis == &m_turret)
        {
            traverse.y = mechanicalPitch(e, pitch);
            return m_hull.hit(m_matrix(m_turret, traverse)) >= 0;
        }
        if (!e.clearance)
            e.clearance.reset(new WeaponClearance(*e.axis, &m_turret));
        Vec3 gun = e.start;
        gun.y = pitch;
        const Mat4 carrier = pose(traverse);
        return e.clearance->hit(m_matrix(*e.axis, gun), &carrier) >= 0;
    }

    bool raise(Elevation& e, const Vec3& from, const Vec3& to)
    {
        const float limit = jointTemplate(*e.axis).m_minRotation.y;
        auto touches = [&](float pitch) { return hit(e, pitch, to); };
        for (float blocked = mechanicalPitch(e, e.pitch); blocked > limit;)
        {
            const float up = (std::max)(limit, blocked - .5f);
            if (!touches(up))
            {
                const float clear = contactAngle(up, blocked, touches);
                if (hit(e, clear, from)) return false;
                place(e, clear);
                return true;
            }
            if (hit(e, up, from)) return false;
            blocked = up;
        }
        return false;
    }

    void place(Elevation& e, float pitch)
    {
        if (pitch == e.pitch) return;
        e.pitch = pitch;
        if (e.axis == &m_turret) return;
        Vec3 angles = e.start;
        angles.y = pitch;
        const Mat4 axisToTurret = compose(m_matrix(*e.axis, angles), e.parentToTraverse);
        for (const auto& part : e.pieces)
            m_hull.moving[part.index].local = compose(part.toAxis, axisToTurret);
    }

    RotationalBundle& m_turret;
    WeaponClearance& m_hull;
    RotationMatrix m_matrix;
    PressingDown m_down;
    std::vector<Elevation> m_axes;
};

} // namespace weaponClearance

// [CHOSEN, not recovered] Limit a weapon against its own vehicle before committing a pose.
inline Vec3 constrainVehicleWeaponRotation(RotationalBundle& control, const Vec3& proposed,
                                        weaponClearance::RotationMatrix relativeAt, weaponClearance::PressingDown pressingDown,
                                        weaponClearance::CommitPitch commit)
{
    if (!control.getParent() || !weaponClearance::isJoint(control)
        || (!control.getChild() && control.getTemplate()->getClassID() != CID_CameraTemplate)
        || !modFeatures::vehicleWeaponClearance())
        return proposed;
    IObject* root = getRootParent(&control);
    if (root->getTemplate()->getClassID() == CID_SoldierTemplate || !root->queryInterface(IID_IPlayerControlObject))
        return proposed;

    const auto& t = weaponClearance::jointTemplate(control);
    const Vec3 applied = weaponClearance::appliedAngles(control);
    Vec3 delta = weaponClearance::travel(proposed, applied, t);
    if (t.m_minRotation.y < -90.f || t.m_maxRotation.y > 90.f
        || (t.m_minRotation.y == 0.f && t.m_maxRotation.y == 0.f && t.m_maxSpeed.y != 0.f))
    {
        const Vec3 alternate = {applied.x + 180.f, 180.f - applied.y, applied.z + 180.f};
        const Vec3 otherDelta = weaponClearance::travel(proposed, alternate, t);
        if (weaponClearance::angleDistance(otherDelta) < weaponClearance::angleDistance(delta))
            delta = otherDelta;
    }
    const float distance = weaponClearance::angleDistance(delta);
    if (!(distance > .00001f))
        return proposed;

    RotationalBundle* joint = weaponClearance::weaponJoint(control);
    if (!joint)
        return proposed;
    weaponClearance::WeaponClearance hull(*joint);
    if (hull.moving.empty()) return proposed;
    weaponClearance::DeckTraverse traverse(*joint, hull, relativeAt, pressingDown,
        &control == joint && t.getInputToYaw() != io::PINone && std::fabs(delta.x) > .00001f);
    auto at = [&](float fraction) -> Vec3 {
        return {proposed.x - (1.f - fraction) * delta.x, proposed.y - (1.f - fraction) * delta.y,
                proposed.z - (1.f - fraction) * delta.z};
    };

    const int steps = static_cast<int>(std::ceil(distance / .5f));
    float clear = 0.f;
    for (int step = 1; step <= steps; ++step)
    {
        float next = static_cast<float>(step) / steps;
        if (!traverse.advance(at(clear), at(next), step == 1))
        {
            while ((next - clear) * distance > .005f)
            {
                const float mid = (clear + next) * .5f;
                if (hull.hit(traverse.pose(at(mid))) >= 0) next = mid;
                else clear = mid;
            }
            const Vec3 stop = traverse.finish(at(clear), commit);
            return {weaponClearance::limitedAngle(stop.x, t.m_minRotation.x, t.m_maxRotation.x),
                    weaponClearance::limitedAngle(stop.y, t.m_minRotation.y, t.m_maxRotation.y),
                    weaponClearance::limitedAngle(stop.z, t.m_minRotation.z, t.m_maxRotation.z)};
        }
        clear = next;
    }
    return traverse.finish(proposed, commit);
}

} } } // namespace dice::hfe::world
#endif
