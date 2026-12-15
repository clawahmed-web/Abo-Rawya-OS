"""Conservative resource estimates; no allocation or VM creation."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Plan:
    ram_mib:int
    vcpus:int
    disk_gib:int
def recommend(ram_mib,cpu_count,free_gib):
    if any(type(v) is not int for v in (ram_mib,cpu_count,free_gib)):
        raise ValueError("Known integer RAM, CPU count and free space required")
    if ram_mib<8192 or cpu_count<4 or free_gib<96:
        raise ValueError("Insufficient host resources for the proposed Windows guest (8 GiB host RAM, 4 CPUs, 96 GiB free minimum)")
    return Plan(min(8192,ram_mib//2//1024*1024),min(4,cpu_count//2),min(128,free_gib-32))
def validate(plan,ram_mib,cpu_count,free_gib):
    if not isinstance(plan,Plan) or any(type(v) is not int for v in (plan.ram_mib,plan.vcpus,plan.disk_gib,ram_mib,cpu_count,free_gib)):
        raise ValueError("Invalid resource plan")
    if not 4096<=plan.ram_mib<=min(ram_mib-4096,ram_mib//2) or not 2<=plan.vcpus<=cpu_count//2 or not 64<=plan.disk_gib<=free_gib-32:
        raise ValueError("Plan must reserve host resources and provide at least 4 GiB RAM, 2 vCPUs and 64 GiB disk")
    return plan
