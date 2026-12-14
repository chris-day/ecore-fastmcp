"""Ecore enum literal decoding before XMI objects are indexed."""
from emf_graphrag.core import Snapshot, config_from_file


def test_declared_enum_literals_and_unset_default(tmp_path):
    metamodel = tmp_path / 'status.ecore'
    metamodel.write_text('''<?xml version="1.0" encoding="UTF-8"?>
<ecore:EPackage xmlns:xmi="http://www.omg.org/XMI"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
  xmlns:ecore="http://www.eclipse.org/emf/2002/Ecore"
  name="status" nsURI="urn:test:status" nsPrefix="status">
  <eClassifiers xsi:type="ecore:EEnum" name="RegistrationStatus">
    <eLiterals name="PROVISIONALLY_REGISTERED" literal="Provisionally Registered"/>
    <eLiterals name="REGISTERED" value="1" literal="Registered"/>
    <eLiterals name="OBSOLETE" value="2" literal="Obsolete"/>
  </eClassifiers>
  <eClassifiers xsi:type="ecore:EClass" name="Item">
    <eStructuralFeatures xsi:type="ecore:EAttribute" name="registrationStatus"
      eType="#//RegistrationStatus" defaultValueLiteral="Provisionally Registered"/>
  </eClassifiers>
</ecore:EPackage>''')
    resource = tmp_path / 'items.xmi'
    resource.write_text('''<?xml version="1.0" encoding="UTF-8"?>
<xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:status="urn:test:status">
  <status:Item xmi:id="registered" registrationStatus="Registered"/>
  <status:Item xmi:id="obsolete" registrationStatus="Obsolete"/>
  <status:Item xmi:id="provisional" registrationStatus="Provisionally Registered"/>
  <status:Item xmi:id="default"/>
</xmi:XMI>''')
    config = tmp_path / 'config.toml'
    config.write_text('''[model]
metamodels = ["status.ecore"]
resources = ["items.xmi"]
allowed_roots = ["."]
source_revision = "enum-test"
[server]
citation_base_url = "https://example.test"
''')

    snapshot = Snapshot(config_from_file(str(config)))
    values = {node['explicit_id']: node['attributes']['registrationStatus']
              for node in snapshot.nodes.values()}
    assert values['registered'] == {'value': 'Registered', 'is_set': True}
    assert values['obsolete'] == {'value': 'Obsolete', 'is_set': True}
    assert values['provisional'] == {'value': 'Provisionally Registered', 'is_set': True}
    assert values['default'] == {'value': 'Provisionally Registered', 'is_set': False}
    assert 'registrationStatus: "Registered" (set=true)' in snapshot.fetch('registered')['text']
    assert snapshot.search_elements('Registered')['results']
