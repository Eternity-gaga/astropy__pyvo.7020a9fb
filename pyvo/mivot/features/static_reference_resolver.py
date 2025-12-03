"""
Class used to resolve each static REFERENCE found in mivot_block.
"""
from copy import deepcopy
from pyvo.mivot.utils.exceptions import MivotException
from pyvo.mivot.utils.xpath_utils import XPath
from pyvo.utils.prototype import prototype_feature


@prototype_feature('MIVOT')
class StaticReferenceResolver:
    """
    Namespace for the function processing the static REFERENCEs
    """

    @staticmethod
    def resolve(annotation_seeker, templates_ref, mivot_block):
        """
        Resolve all static REFERENCEs found in the mivot_block.
        The referenced objects are first searched in GLOBALS and then in the templates_ref table.
        REFERENCE elements are replaced with the referenced objects set with the roles of the REFERENCEs.
        Works even if REFERENCE tags are numbered by the former processing.
        Parameters
        ----------
        annotation_seeker : AnnotationSeeker
            Utility to extract desired elements from the mapping block.
        templates_ref : str
            Identifier of the table where the mivot_block comes from.
        mivot_block : xml.etree.ElementTree
            The XML element object.
        Returns
        -------
        int
            The number of references resolved.
        Raises
        ------
        MappingException
            If the reference cannot be resolved.
        NotImplementedError
            If the reference is dynamic.
        """
        resolved_count = 0
        # Find all REFERENCE elements in the mivot_block
        references = XPath.find_all(mivot_block, ".//REFERENCE")
        
        for ref in references:
            ref_id = ref.get("dmref")
            if not ref_id:
                continue  # Skip if no reference ID
            
            # Check if it's a dynamic reference
            if ref.get("dmrole") and "dynamic" in ref.get("dmrole").lower():
                raise NotImplementedError("Dynamic references are not supported")
            
            # First try to find in GLOBALS
            referenced_obj = XPath.find_element(
                mivot_block, 
                f"./GLOBALS//*[@ID='{ref_id}']"
            )
            
            # If not found in GLOBALS, try in templates_ref
            if referenced_obj is None:
                referenced_obj = XPath.find_element(
                    mivot_block,
                    f"./TEMPLATES[@templates_ref='{templates_ref}']//*[@ID='{ref_id}']"
                )
            
            if referenced_obj is None:
                raise MivotException(f"Reference {ref_id} not found in GLOBALS or templates")
            
            # Create a deep copy of the referenced object
            referenced_obj_copy = deepcopy(refered_obj)
            
            # Preserve the role from the reference
            if ref.get("dmrole"):
                referenced_obj_copy.set("dmrole", ref.get("dmrole"))
            
            # Replace the REFERENCE with the referenced object
            parent = ref.parent
            parent.replace(ref, referenced_obj_copy)
            resolved_count += 1
            
        return resolved_count
