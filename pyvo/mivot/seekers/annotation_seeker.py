# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Utilities for extracting sub-blocks from a MIVOT mapping block.
"""
import logging
from pyvo.mivot.utils.exceptions import MivotException, MappingException
from pyvo.mivot.utils.vocabulary import Att, Ele
from pyvo.mivot.utils.vocabulary import Constant
from pyvo.mivot.utils.xpath_utils import XPath
from pyvo.utils.prototype import prototype_feature


@prototype_feature('MIVOT')
class AnnotationSeeker:
    """
    This class provides tools for extracting mapping sub-blocks commonly used by other stake-holders.
    All functions using the mapping employ this class to obtain XML elements.
    To simplify the job for other tools, the XML namespace is removed from the mapping block.
    Attributes:
    ----------
    _xml_block (~`xml.etree.ElementTree.Element`): Full mapping block.
    _globals_block (~`xml.etree.ElementTree.Element` or None): GLOBALS block.
    _templates_blocks (dict): Templates dictionary where keys are tableref and values are XML-TEMPLATES.
    """

    def __init__(self, xml_block):
        """
        Initializes the AnnotationSeeker.
        - Split the mapping as elements of interest.
        - Remove the name_spaces.
        - Append numbers to JOIN/REFERENCE.
        Parameters
        ----------
        xml_block (~`xml.etree.ElementTree.Element`):  XML mapping block
        """
        self._xml_block = xml_block
        self._globals_block = None
        self._templates_blocks = {}
        
        self._find_globals_block()
        self._find_templates_blocks()
        self._rename_ref_and_join()

    def _find_globals_block(self):
        """
        Extract the GLOBALS element from the XML mapping block
        and store its reference.
        """
        for child in self._xml_block:
            if self._name_match(child.tag, Ele.GLOBALS):
                self._globals_block = child
                break

    def _find_templates_blocks(self):
        """
        Search the TEMPLATES elements from the XML mapping block and store its reference.
        This method iterates through the children of the XML mapping block, identifies TEMPLATES blocks,
        and associates them with their respective @tableref values in the _templates_blocks dictionary.
        Returns
        -------
        dict: TEMPLATES tablerefs and their mapping blocks {'tableref': mapping_block, ...}
        Raises
        ------
        MivotElementNotFound
        If a TEMPLATES block is found without a @tableref attribute,
        and there are already other TEMPLATES blocks.
        """
        for child in self._xml_block:
            if self._name_match(child.tag, Ele.TEMPLATES):
                tableref = child.get(Att.TABLEREF)
                if tableref is None and len(self._templates_blocks) > 0:
                    raise MivotException("TEMPLATES block without tableref found")
                if tableref is not None:
                    self._templates_blocks[tableref] = child

    def _rename_ref_and_join(self):
        """
        Tag specified elements with a numerical suffix to make them unique.
        This is necessary to avid confusions when resolving cross references
        between elements
        The elements that are renamed are:
        - JOIN
        - REFERENCE
        """
        counter = 1
        for elem in self._xml_block.iter():
            if self._name_match(elem.tag, Ele.JOIN) or self._name_match(elem.tag, Ele.REFERENCE):
                elem.set(Att.ID, f"{elem.get(Att.ID, '')}_{counter}")
                counter += 1

    @staticmethod
    def _name_match(name, expected):
        """
        Return true if name matches expected whatever the namespace
        Parameters
        ----------
        name (str): Name to compare
        expected (str): Expected name for the comparison
        Returns
        -------
        bool
        """
        if name is None:
            return False
        return name.split('}')[-1] == expected if '}' in name else name == expected

    @property
    def globals_block(self):
        """
        GLOBALS getter
        """
        return self._globals_block

    def get_globals_collections(self):
        """
        Return a list of all GLOBALS/COLLECTION elements.
        These collections have no @dmroles but often @dmids.
        They have particular roles
        - Used by references (e.g., filter definition)
        - Used as head of the mapped model (e.g., [Cube instance])
        Returns
        -------
        list: GLOBALS/COLLECTION elements
        """
        if self._globals_block is None:
            return []
        return [elem for elem in self._globals_block if self._name_match(elem.tag, Ele.COLLECTION)]

    def get_models(self):
        """
        Get the declared MODELs and their URLs.
        Returns
        -------
        dict: MODELs and their URLs {'model': [url], ...}
        """
        models = {}
        for elem in self._xml_block.iter():
            if self._name_match(elem.tag, Ele.MODEL):
                name = elem.get(Att.NAME)
                url = elem.get(Att.URL)
                if name and url:
                    models.setdefault(name, []).append(url)
        return models

    def get_templates_tableref(self):
        """
        Get all @tableref of the mapping.
        Returns
        -------
        list: @tableref found in the mapping
        """
        return list(self._templates_blocks.keys())

    def get_templates(self):
        """
        Return a list of TEMPLATES @tableref.
        Returns
        -------
        list: TEMPLATES tablerefs
        """
        return list(self._templates_blocks.keys())

    def get_templates_block(self, tableref):
        """
        Return the TEMPLATES mapping block of the table matching @tableref.
        If tableref is None returns all values of templates_blocks.
        Parameters
        ----------
        tableref (str): @tableref of the searched TEMPLATES
        Returns
        -------
        dict: TEMPLATES tablerefs and their mapping blocks {'tableref': mapping_block, ...}
        """
        if tableref is None:
            return self._templates_blocks
        return self._templates_blocks.get(tableref)

    def get_instance_dmtypes(self):
        """
        Get @dmtypes of all mapped instances
        Returns
        -------
        dict:  @dmtypes of all mapped instances {GLOBALS: [], TEMPLATES: {}}
        """
        result = {"GLOBALS": [], "TEMPLATES": {}}
        
        # Process GLOBALS instances
        if self._globals_block:
            for instance in self._globals_block.iter():
                if self._name_match(instance.tag, Ele.INSTANCE):
                    dmtype = instance.get(Att.DMTYPE)
                    if dmtype:
                        result["GLOBALS"].append(dmtype)
        
        # Process TEMPLATES instances
        for tableref, template in self._templates_blocks.items():
            result["TEMPLATES"][tableref] = []
            for instance in template.iter():
                if self._name_match(instance.tag, Ele.INSTANCE):
                    dmtype = instance.get(Att.DMTYPE)
                    if dmtype:
                        result["TEMPLATES"][tableref].append(dmtype)
        
        return result

    def get_instance_by_dmtype(self, dmtype_pattern):
        """
        Get all the mapped instances that have a @dmtype containing dmtype_pattern
        Parameters
        ----------
        dmtype_pattern (str): @dmtype looked for
        Returns
        -------
        dict: @dmtypes of all mapped instances {'dmtype': [instance], ...}
        """
        result = {}
        
        # Search in GLOBALS
        if self._globals_block:
            for instance in self._globals_block.iter():
                if self._name_match(instance.tag, Ele.INSTANCE):
                    dmtype = instance.get(Att.DMTYPE)
                    if dmtype and dmtype_pattern in dmtype:
                        result.setdefault(dmtype, []).append(instance)
        
        # Search in TEMPLATES
        for template in self._templates_blocks.values():
            for instance in template.iter():
                if self._name_match(instance.tag, Ele.INSTANCE):
                    dmtype = instance.get(Att.DMTYPE)
                    if dmtype and dmtype_pattern in dmtype:
                        result.setdefault(dmtype, []).append(instance)
        
        return result

    def get_globals_instances(self):
        """
        Return the list of all GLOBALS/INSTANCE elements.
        These collections have no @dmroles but often @dmids.
        They have particular roles when:
        - Used by references (e.g., filter definition)
        - Used as head of the mapped model (e.g., Cube instance)
        Returns
        -------
        list: GLOBALS/INSTANCE elements
        """
        if self._globals_block is None:
            return []
        return [elem for elem in self._globals_block if self._name_match(elem.tag, Ele.INSTANCE)]

    def get_globals_instance_dmids(self):
        """
        Get a list of @dmid for GLOBALS/INSTANCE.
        Returns
        -------
        list: @dmid of GLOBALS/INSTANCE
        """
        return [inst.get(Att.DMID) for inst in self.get_globals_instances() if inst.get(Att.DMID)]

    def get_globals_instance_by_dmid(self, dmid):
        """
        Get the GLOBALS/INSTANCE with @dmid=dmid.
        Parameters
        ----------
        dmid (str): @dmid of the searched GLOBALS/INSTANCE
        Returns
        -------
        dict: `~xml.etree.ElementTree.Element`
        """
        for inst in self.get_globals_instances():
            if inst.get(Att.DMID) == dmid:
                return inst
        return None

    def get_globals_instance_dmtypes(self):
        """
        Get the list the @dmtype GLOBALS/INSTANCE.
        Returns
        -------
        list:  @dmtype of GLOBALS/INSTANCE
        """
        return [inst.get(Att.DMTYPE) for inst in self.get_globals_instances() if inst.get(Att.DMTYPE)]

    def get_templates_instance_by_dmid(self, tableref, dmid):
        """
        Get the TEMPLATES/INSTANCE with @dmid=dmid and TEMPLATES@tableref=tableref.
        Parameters
        ----------
        tableref (str): @tableref of the searched TEMPLATES
        dmid (str): @dmid of the searched TEMPLATES/INSTANCE
        Returns
        -------
        dict: ~`xml.etree.ElementTree.Element`
        """
        template = self._templates_blocks.get(tableref)
        if template is None:
            return None
        for inst in template.iter():
            if self._name_match(inst.tag, Ele.INSTANCE) and inst.get(Att.DMID) == dmid:
                return inst
        return None

    def get_globals_instance_from_collection(self, sourceref, pk_value):
        """
        Get the GLOBALS/COLLECTION[@dmid=sourceref]/INSTANCE/PRIMARY_KEY[@value='pk_value'].
        Parameters
        ----------
        sourceref (str): @dmid of the searched GLOBALS/COLLECTION
        pk_value:  (str): @value of the searched GLOBALS/COLLECTION/INSTANCE/PRIMARY_KEY
        Returns
        -------
        dict: ~`xml.etree.ElementTree.Element`
        """
        collection = self.get_globals_collection(sourceref)
        if collection is None:
            return None
        for inst in collection:
            if self._name_match(inst.tag, Ele.INSTANCE):
                for pk in inst.iter():
                    if (self._name_match(pk.tag, Ele.PRIMARY_KEY) and 
                        pk.get(Att.VALUE) == pk_value):
                        return inst
        return None

    def get_globals_collection(self, dmid):
        """
        Get the GLOBALS/COLLECTION with @dmid=dmid.
        Parameters
        ----------
        dmid (str):@dmid of the searched GLOBALS/COLLECTION
        Returns
        -------
        dict: `xml.etree.ElementTree.Element`
        """
        for coll in self.get_globals_collections():
            if coll.get(Att.DMID) == dmid:
                return coll
        return None

    def get_globals_collection_dmids(self):
        """
        Get the list of all the @dmid of GLOBALS/COLLECTION.
        Returns
        -------
        list: @dmid of GLOBALS/COLLECTION
        """
        return [coll.get(Att.DMID) for coll in self.get_globals_collections() if coll.get(Att.DMID)]

    def get_globals_collection_dmtypes(self):
        """
        Get the list of the @dmtype of GLOBALS/COLLECTION/INSTANCE.
        Used for collections of static objects.
        Returns
        -------
        list: @dmtype of GLOBALS/COLLECTION/INSTANCE
        """
        dmtypes = []
        for coll in self.get_globals_collections():
            for inst in coll:
                if self._name_match(inst.tag, Ele.INSTANCE):
                    dmtype = inst.get(Att.DMTYPE)
                    if dmtype:
                        dmtypes.append(dmtype)
        return dmtypes

    def get_collection_item_by_primarykey(self, coll_dmid, key_value):
        """
        Get the GLOBALS/COLLECTION/INSTANCE with COLLECTION@dmid=dmid and
        INSTANCE with a PRIMARY_key which @value matches key_value.
        An exception is raised if there is less or more than one element matching the criteria.
        The 2 parameters match the dynamic REFERENCE definition.
        Parameters
        ----------
        coll_dmid (str): @dmid of the searched GLOBALS/COLLECTION
        key_value (str): @value of the searched GLOBALS/COLLECTION/INSTANCE/PRIMARY_KEY
        Returns
        -------
        dict: ~`xml.etree.ElementTree.Element`
        Raises
        ------
        MivotElementNotFound: If no element matches the criteria.
        MappingException: If more than one element matches the criteria.
        """
        collection = self.get_globals_collection(coll_dmid)
        if collection is None:
            raise MivotException(f"No collection found with dmid={coll_dmid}")
        
        matches = []
        for inst in collection:
            if self._name_match(inst.tag, Ele.INSTANCE):
                for pk in inst.iter():
                    if (self._name_match(pk.tag, Ele.PRIMARY_KEY) and 
                        pk.get(Att.VALUE) == key_value):
                        matches.append(inst)
        
        if not matches:
            raise MivotException(f"No instance found with primary key value={key_value}")
        if len(matches) > 1:
            raise MappingException(f"Multiple instances found with primary key value={key_value}")
        
        return matches[0]
