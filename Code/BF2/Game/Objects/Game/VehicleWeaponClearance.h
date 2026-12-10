#ifndef GAME_OBJECTS_GAME_VEHICLEWEAPONCLEARANCE_H
#define GAME_OBJECTS_GAME_VEHICLEWEAPONCLEARANCE_H

#include "RotationalBundle.h"
#include "WeaponMeshContact.h"
#include "../ObjectLayoutAccess.h"
#include "../RotationalBundleTemplate.h"
#include "../../../Core/Ids.h"

namespace dice { namespace hfe { namespace world { namespace weaponClearance {

inline Mat4 compose(const Mat4& local, const Mat4& parent)
{
    Mat4 result;
    result.mult(local, parent);
    return result;
}

inline Mat4 inverse(const Mat4& transform)
{
    Mat4 result;
    result.setInverse(transform);
    return result;
}

inline bool isJoint(IObject& node)
{
    const unsigned int type = node.getTemplate()->getClassID();
    return type == CID_RotationalBundleTemplate || type == CID_CameraTemplate;
}

inline bool containsInterface(IObject& node, unsigned int iid)
{
    if (node.queryInterface(iid))
        return true;
    for (IObject* child = node.getChild(); child; child = child->getSibling())
        if (child->getTemplate()->getClassID() != CID_SoldierTemplate && containsInterface(*child, iid))
            return true;
    return false;
}

inline const RotationalBundleTemplate& jointTemplate(const IObject& node)
{
    return *static_cast<const RotationalBundleTemplate*>(node.getTemplate());
}

// Use vehicle-local coordinates throughout, including when the vehicle itself is moving.
inline Mat4 toAncestor(IObject* part, const IObject* ancestor, bool neutral)
{
    Mat4 result = Mat4::getIdentity();
    while (part != ancestor)
    {
        const Mat4& relative = neutral && isJoint(*part)
            ? *static_cast<RotationalBundle*>(part)->getBundleTransformation()
            : part->getRelativeTransformation();
        result = compose(result, relative);
        part = part->getParent();
    }
    return result;
}

inline void addMesh(std::vector<IObject*>& parts, IObject* node)
{
    if (object_detail::LayoutAccess::collisionMesh(node)
        && std::find(parts.begin(), parts.end(), node) == parts.end())
        parts.push_back(node);
}

inline void collectMeshes(IObject* node, IObject* skip, std::vector<IObject*>& parts)
{
    if (node == skip || node->getTemplate()->getClassID() == CID_SoldierTemplate)
        return;
    addMesh(parts, node);
    for (IObject* child = node->getChild(); child; child = child->getSibling())
        collectMeshes(child, skip, parts);
}

inline bool carriesElevatingGun(IObject* node)
{
    for (IObject* child = node->getChild(); child; child = child->getSibling())
    {
        if (child->queryInterface(IID_IPlayerControlObject))
            continue;
        if (isJoint(*child) && jointTemplate(*child).getInputToPitch() != io::PINone
            && containsInterface(*child, IID_IWeaponObject))
            return true;
        if (carriesElevatingGun(child))
            return true;
    }
    return false;
}

// The visible barrel may belong to the weapon, a child mesh, or its elevating cradle.
inline void collectGuns(IObject* node, IObject* joint, std::vector<IObject*>& parts)
{
    if (node->getTemplate()->getClassID() == CID_SoldierTemplate)
        return;
    if (node->queryInterface(IID_IWeaponObject))
    {
        collectMeshes(node, nullptr, parts);
        for (IObject* mount = node->getParent(); mount; mount = mount->getParent())
        {
            // Auxiliary weapons can attach directly to the turret that carries the main gun.
            // The turret shell is then the carriage, not the auxiliary weapon's barrel.
            if (isJoint(*mount) && jointTemplate(*mount).getInputToYaw() != io::PINone
                && jointTemplate(*mount).getInputToPitch() == io::PINone && carriesElevatingGun(mount))
                break;
            addMesh(parts, mount);
            if (mount == joint || (isJoint(*mount)
                && (jointTemplate(*mount).getInputToPitch() != io::PINone
                    || jointTemplate(*mount).getInputToYaw() != io::PINone)))
                break;
        }
        return;
    }
    for (IObject* child = node->getChild(); child; child = child->getSibling())
        collectGuns(child, joint, parts);
}

class WeaponClearance
{
public:
    struct MovingPart
    {
        IObject* object;
        Mat4 local;                  // Part to the controlled joint, before joint rotation.
        ICollisionMesh* mesh;
        Mat4 neutralToRoot;
        Vec3 pivot;
    };

    std::vector<MovingPart> moving;

    // Snapshot the current assembly. An optional carrier is a strict ancestor of the joint.
    explicit WeaponClearance(RotationalBundle& joint, RotationalBundle* carrier = nullptr)
    {
        std::vector<IObject*> guns;
        collectGuns(&joint, &joint, guns);
        if (guns.empty())
            return;

        IObject* root = getRootParent(&joint);
        for (IObject* gun : guns)
        {
            const Vec3 pivot = meshContact::transform(inverse(toAncestor(gun, &joint, true)),
                                                       jointTemplate(joint).m_pivotPosition);
            moving.push_back({gun, toAncestor(gun, &joint, false), mesh(gun),
                              toAncestor(gun, root, true), pivot});
        }

        const Mat4 parentToRoot = toAncestor(joint.getParent(), root, false);
        Mat4 carrierParentToRoot = Mat4::getIdentity();
        if (carrier)
        {
            m_parentToCarrier = toAncestor(joint.getParent(), carrier, false);
            m_carrierRelative = carrier->getRelativeTransformation();
            if (carrier != root)
                carrierParentToRoot = toAncestor(carrier->getParent(), root, false);
        }

        std::vector<IObject*> obstacles;
        collectMeshes(root, &joint, obstacles);
        for (IObject* part : obstacles)
        {
            const bool external = carrier && !inSubtree(part, carrier);
            const Mat4 rootToPart = inverse(toAncestor(part, root, false));
            m_obstacles.push_back({mesh(part), compose(external ? carrierParentToRoot : parentToRoot, rootToPart),
                                   inverse(toAncestor(part, root, true)), external});
        }
        m_sockets.resize(moving.size() * m_obstacles.size());
    }

    // Return the first obstructed moving index, or -1. A trial carrier rotation affects
    // the assembly's relationship to external obstacles. Siblings on the carrier move with it.
    int hit(const Mat4& jointRelative, const Mat4* carrierRelative = nullptr)
    {
        const Mat4 trialCarrier = compose(m_parentToCarrier, carrierRelative ? *carrierRelative : m_carrierRelative);
        for (size_t i = 0; i < moving.size(); ++i)
        {
            const MovingPart& gun = moving[i];
            const Mat4 local = compose(gun.local, jointRelative);
            const Mat4 carried = compose(local, trialCarrier);
            for (size_t j = 0; j < m_obstacles.size(); ++j)
            {
                const Obstacle& part = m_obstacles[j];
                const Mat4 relative = compose(part.external ? carried : local, part.toObstacle);
                Socket& socket = m_sockets[i * m_obstacles.size() + j];
                if (!socket.measured)
                {
                    if (!meshesCross(*gun.mesh, relative, *part.mesh))
                        continue;
                    const Mat4 neutral = compose(gun.neutralToRoot, part.neutralFromRoot);
                    socket.contact = measureMountContact(*gun.mesh, neutral, *part.mesh, gun.pivot);
                    socket.measured = true;
                }
                if (meshesCross(*gun.mesh, relative, *part.mesh, &socket.contact))
                    return static_cast<int>(i);
            }
        }
        return -1;
    }

private:
    struct Obstacle
    {
        ICollisionMesh* mesh;
        Mat4 toObstacle;           // From the carrier's parent for external parts, otherwise the joint's parent.
        Mat4 neutralFromRoot;
        bool external;
    };

    struct Socket
    {
        bool measured = false;
        MountContact contact{};
    };

    static ICollisionMesh* mesh(IObject* part)
    {
        return static_cast<ICollisionMesh*>(object_detail::LayoutAccess::collisionMesh(part));
    }

    static bool inSubtree(IObject* part, const IObject* ancestor)
    {
        for (; part; part = part->getParent())
            if (part == ancestor)
                return true;
        return false;
    }

    Mat4 m_parentToCarrier = Mat4::getIdentity();
    Mat4 m_carrierRelative = Mat4::getIdentity();
    std::vector<Obstacle> m_obstacles;
    std::vector<Socket> m_sockets;
};

} } } } // namespace dice::hfe::world::weaponClearance

#endif
