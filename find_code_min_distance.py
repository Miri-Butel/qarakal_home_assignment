P_PHYS = 0.001  # fixed physical error rate
DESIRED_FAIL_PROB = 0.01  # desired logical error probability
CODE_PREFACTOR = 0.1  # Fowler & Gidney (2018)
CODE_P_TH = 0.01  # Fowler & Gidney (2018)
MAX_CODE_DISTANCE = 1000  # maximum code distance to search for


def code_logical_error(p_phys: float, p_th: float, 
                       code_constant: float, distance: int) -> float:
    """
    Calculate the logical error probability of a quantum error-correcting code.

    Args:
        p_phys (float): Physical error probability (0 <= p_phys <= 1).
        p_th (float): Threshold error probability of the code (0 <= p_th <= 1).
        code_constant (float): A constant that depends on the specific code used.
        distance (int): The code distance, which determines the number of errors
                        that can be corrected (must be a positive integer).
    Returns:
        float: Logical error probability.
    """
    if not (0 <= p_phys <= 1):
        raise ValueError("Physical error probability must be between 0 and 1.")
    if not (0 <= p_th <= 1):
        raise ValueError("Threshold error probability must be between 0 and 1.")
    if code_constant <= 0:
        raise ValueError("Code constant must be positive.")
    if distance <= 0:
        raise ValueError("Code distance must be a positive integer.")

    # Calculate the logical error probability using a simplified model
    logical_error_prob = code_constant * (p_phys / p_th) ** ((distance+1) // 2)
    return min(logical_error_prob, 1.0)  # Ensure it does not exceed 1.0

def find_code_min_distance(p_phys: float, p_th: float, code_constant: float,
                           est_logi_depth: int, est_logi_qubits: int, desired_fail_prob: float) -> int:
    """
    Find the minimum code distance required to achieve a desired logical error probability.

    Args:
        p_phys (float): Physical error probability (0 <= p_phys <= 1).
        p_th (float): Threshold error probability of the code (0 <= p_th <= 1).
        code_constant (float): A constant that depends on the specific code used.
        est_logi_depth (int): Estimated logical circuit depth.
        est_logi_qubits (int): Estimated number of logical qubits.
        desired_fail_prob (float): Desired logical error probability (0 <= desired_fail_prob <= 1).

    Returns:
        int: Minimum code distance required to achieve the desired logical error probability.
    """
    # Binary search for the minimum code distance
    low = 1
    high = MAX_CODE_DISTANCE

    while low < high:
        mid = (low + high) // 2
        logical_error = code_logical_error(p_phys, p_th, code_constant, mid)
        fail_prob = 1 - (1 - logical_error) ** (est_logi_depth * est_logi_qubits * mid)
        # print(f"Checking code distance {mid}: logical error probability = {logical_error:.4e}, fail probability = {fail_prob:.4e}, desirable? {fail_prob <= desired_fail_prob}")
        if fail_prob <= desired_fail_prob:
            high = mid
        else:
            low = mid + 1

    if low >= MAX_CODE_DISTANCE:
        raise ValueError("Could not find a suitable code distance within the search range.")
    
    return low


if __name__ == "__main__":
    # fill in these values from the execution of fault_tolerant_circuit.py and
    est_logi_depth = 1953  # estimated logical circuit depth
    est_logi_qubits = 14   # estimated number of logical qubits

    min_distance = find_code_min_distance(P_PHYS, CODE_P_TH, CODE_PREFACTOR,
                                          est_logi_depth, est_logi_qubits, DESIRED_FAIL_PROB)
    print(f"Minimum code distance required: {min_distance}")

    # Estimate the number of physical qubits required for the code distance
    syndrome_qubits = est_logi_qubits * (min_distance**2 - 1)
    encoded_qubits = est_logi_qubits * min_distance**2
    physical_qubits_count = encoded_qubits + syndrome_qubits
    print(f"Estimated physical qubits required: {physical_qubits_count}")