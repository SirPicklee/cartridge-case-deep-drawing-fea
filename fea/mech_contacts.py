# Mechanical scripting (Automation > Scripting): frictional contacts BLANK-DIE and
# BLANK-PUNCH on ALL edges of the bodies. Needed after "Replace Geometry" when the
# blank outline has many edges (2nd draw): the old contact scoping keeps only a few.
# Then, by hand, for both contacts: Advanced > Normal Stiffness = Factor, 0.1;
# Update Stiffness = Each Iteration (softer contact against force chatter).
MU = {"DIE": 0.05, "PUNCH": 0.25}   # lubricated die, rough punch (2nd-draw friction study)

model = ExtAPI.DataModel.Project.Model
bodies = {}
for b in model.Geometry.GetChildren(DataModelObjectCategory.Body, True):
    bodies[b.Name.split("|")[-1].upper()] = b

def edge_sel(name):
    ids = [e.Id for e in bodies[name].GetGeoBody().Edges]
    s = ExtAPI.SelectionManager.CreateSelectionInfo(SelectionTypeEnum.GeometryEntities)
    s.Ids = ids
    return s, len(ids)

groups = model.Connections.GetChildren(DataModelObjectCategory.ConnectionGroup, True)
contacts = groups[0] if groups else model.Connections.AddConnectionGroup()

# remove existing contact regions
for c in list(contacts.GetChildren(DataModelObjectCategory.ContactRegion, True)):
    c.Delete()

for tgt in ("DIE", "PUNCH"):
    c = contacts.AddContactRegion()
    src, n1 = edge_sel("BLANK")
    dst, n2 = edge_sel(tgt)
    c.SourceLocation = src
    c.TargetLocation = dst
    c.ContactType = ContactType.Frictional
    c.FrictionCoefficient = MU[tgt]
    c.Name = "BLANK - " + tgt
    print("BLANK - %s: %d contact edges, %d target edges, mu %g" % (tgt, n1, n2, MU[tgt]))
