import psutil
import platform
import socket
import time
import os
import sys
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import logging
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

class SystemInfoCollector:
    def __init__(self):
        self.start_time = time.time()
        self.executor = ThreadPoolExecutor(max_workers=5)

    def get_all_system_info(self) -> Dict[str, Any]:
        """
        Collect comprehensive system information
        """
        try:
            with ThreadPoolExecutor() as executor:
                # Run collection in parallel for better performance
                cpu_future = executor.submit(self.get_cpu_info)
                memory_future = executor.submit(self.get_memory_info)
                disk_future = executor.submit(self.get_disk_info)
                network_future = executor.submit(self.get_network_info)
                system_future = executor.submit(self.get_system_info)
                process_future = executor.submit(self.get_process_info)
                docker_future = executor.submit(self.get_docker_info)
                gpu_future = executor.submit(self.get_gpu_info)
                
                # Collect results
                system_info = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "uptime": self.get_uptime(),
                    "system": system_future.result(),
                    "cpu": cpu_future.result(),
                    "memory": memory_future.result(),
                    "disk": disk_future.result(),
                    "network": network_future.result(),
                    "process": process_future.result(),
                    "docker": docker_future.result(),
                    "gpu": gpu_future.result(),
                    "python": self.get_python_info(),
                    "application": self.get_application_info()
                }
            
            return system_info
            
        except Exception as e:
            logger.error(f"Error collecting system info: {e}")
            return self.get_basic_system_info()

    def get_basic_system_info(self) -> Dict[str, Any]:
        """Fallback basic system info"""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "uptime": self.get_uptime(),
            "system": {
                "platform": platform.platform(),
                "hostname": socket.gethostname(),
                "error": "Detailed system info unavailable"
            },
            "application": self.get_application_info()
        }

    def get_cpu_info(self) -> Dict[str, Any]:
        """Get comprehensive CPU information"""
        try:
            # CPU times
            cpu_times = psutil.cpu_times()
            cpu_times_percent = psutil.cpu_times_percent(interval=0.1)
            
            # CPU stats
            cpu_stats = psutil.cpu_stats()
            
            # CPU frequency
            try:
                cpu_freq = psutil.cpu_freq()
                current_freq = cpu_freq.current if cpu_freq else None
                max_freq = cpu_freq.max if cpu_freq else None
            except:
                current_freq = None
                max_freq = None
            
            return {
                "physical_cores": psutil.cpu_count(logical=False),
                "logical_cores": psutil.cpu_count(logical=True),
                "usage_percent": psutil.cpu_percent(interval=0.1),
                "usage_per_core": psutil.cpu_percent(interval=0.1, percpu=True),
                "times": {
                    "user": cpu_times.user,
                    "system": cpu_times.system,
                    "idle": cpu_times.idle,
                    "nice": getattr(cpu_times, 'nice', 0),
                    "iowait": getattr(cpu_times, 'iowait', 0),
                    "irq": getattr(cpu_times, 'irq', 0),
                    "softirq": getattr(cpu_times, 'softirq', 0),
                    "steal": getattr(cpu_times, 'steal', 0),
                    "guest": getattr(cpu_times, 'guest', 0)
                },
                "times_percent": {
                    "user": getattr(cpu_times_percent, 'user', 0),
                    "system": getattr(cpu_times_percent, 'system', 0),
                    "idle": getattr(cpu_times_percent, 'idle', 0)
                },
                "stats": {
                    "ctx_switches": cpu_stats.ctx_switches,
                    "interrupts": cpu_stats.interrupts,
                    "soft_interrupts": cpu_stats.soft_interrupts,
                    "syscalls": cpu_stats.syscalls
                },
                "frequency": {
                    "current_mhz": current_freq,
                    "max_mhz": max_freq
                },
                "load_average": self.get_load_average()
            }
        except Exception as e:
            logger.error(f"Error getting CPU info: {e}")
            return {"error": str(e)}

    def get_memory_info(self) -> Dict[str, Any]:
        """Get comprehensive memory information"""
        try:
            virtual_memory = psutil.virtual_memory()
            swap_memory = psutil.swap_memory()
            
            return {
                "virtual": {
                    "total_bytes": virtual_memory.total,
                    "available_bytes": virtual_memory.available,
                    "used_bytes": virtual_memory.used,
                    "free_bytes": virtual_memory.free,
                    "usage_percent": virtual_memory.percent,
                    "buffers": getattr(virtual_memory, 'buffers', 0),
                    "cached": getattr(virtual_memory, 'cached', 0),
                    "shared": getattr(virtual_memory, 'shared', 0)
                },
                "swap": {
                    "total_bytes": swap_memory.total,
                    "used_bytes": swap_memory.used,
                    "free_bytes": swap_memory.free,
                    "usage_percent": swap_memory.percent,
                    "sin": swap_memory.sin,
                    "sout": swap_memory.sout
                },
                "human_readable": {
                    "virtual_total": self._bytes_to_human(virtual_memory.total),
                    "virtual_used": self._bytes_to_human(virtual_memory.used),
                    "virtual_available": self._bytes_to_human(virtual_memory.available),
                    "swap_total": self._bytes_to_human(swap_memory.total),
                    "swap_used": self._bytes_to_human(swap_memory.used)
                }
            }
        except Exception as e:
            logger.error(f"Error getting memory info: {e}")
            return {"error": str(e)}

    def get_disk_info(self) -> Dict[str, Any]:
        """Get comprehensive disk information"""
        try:
            disk_usage = psutil.disk_usage('/')
            disk_io = psutil.disk_io_counters()
            partitions = []
            
            for partition in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    partitions.append({
                        "device": partition.device,
                        "mountpoint": partition.mountpoint,
                        "fstype": partition.fstype,
                        "opts": partition.opts,
                        "total_bytes": usage.total,
                        "used_bytes": usage.used,
                        "free_bytes": usage.free,
                        "usage_percent": usage.percent
                    })
                except Exception as e:
                    partitions.append({
                        "device": partition.device,
                        "mountpoint": partition.mountpoint,
                        "error": str(e)
                    })
            
            disk_info = {
                "partitions": partitions,
                "root": {
                    "total_bytes": disk_usage.total,
                    "used_bytes": disk_usage.used,
                    "free_bytes": disk_usage.free,
                    "usage_percent": disk_usage.percent
                },
                "human_readable": {
                    "root_total": self._bytes_to_human(disk_usage.total),
                    "root_used": self._bytes_to_human(disk_usage.used),
                    "root_free": self._bytes_to_human(disk_usage.free)
                }
            }
            
            if disk_io:
                disk_info["io"] = {
                    "read_count": disk_io.read_count,
                    "write_count": disk_io.write_count,
                    "read_bytes": disk_io.read_bytes,
                    "write_bytes": disk_io.write_bytes,
                    "read_time": disk_io.read_time,
                    "write_time": disk_io.write_time
                }
            
            return disk_info
        except Exception as e:
            logger.error(f"Error getting disk info: {e}")
            return {"error": str(e)}

    def get_network_info(self) -> Dict[str, Any]:
        """Get comprehensive network information"""
        try:
            net_io = psutil.net_io_counters()
            net_connections = psutil.net_connections()
            net_if_addrs = psutil.net_if_addrs()
            net_if_stats = psutil.net_if_stats()
            
            interfaces = {}
            for interface, addrs in net_if_addrs.items():
                interfaces[interface] = {
                    "addresses": [
                        {
                            "family": str(addr.family),
                            "address": addr.address,
                            "netmask": addr.netmask,
                            "broadcast": addr.broadcast
                        } for addr in addrs
                    ],
                    "stats": {
                        "is_up": net_if_stats[interface].isup,
                        "duplex": net_if_stats[interface].duplex,
                        "speed_mbps": net_if_stats[interface].speed,
                        "mtu": net_if_stats[interface].mtu
                    } if interface in net_if_stats else {}
                }
            
            network_info = {
                "interfaces": interfaces,
                "connections_count": len(net_connections)
            }
            
            if net_io:
                network_info["io"] = {
                    "bytes_sent": net_io.bytes_sent,
                    "bytes_recv": net_io.bytes_recv,
                    "packets_sent": net_io.packets_sent,
                    "packets_recv": net_io.packets_recv,
                    "errin": net_io.errin,
                    "errout": net_io.errout,
                    "dropin": net_io.dropin,
                    "dropout": net_io.dropout
                }
            
            return network_info
        except Exception as e:
            logger.error(f"Error getting network info: {e}")
            return {"error": str(e)}

    def get_system_info(self) -> Dict[str, Any]:
        """Get system information"""
        try:
            boot_time = datetime.fromtimestamp(psutil.boot_time())
            
            return {
                "platform": platform.platform(),
                "system": platform.system(),
                "node_name": platform.node(),
                "release": platform.release(),
                "version": platform.version(),
                "machine": platform.machine(),
                "processor": platform.processor(),
                "architecture": platform.architecture(),
                "hostname": socket.gethostname(),
                "ip_address": socket.gethostbyname(socket.gethostname()),
                "boot_time": boot_time.isoformat(),
                "boot_time_ago": str(datetime.now() - boot_time),
                "users": [user._asdict() for user in psutil.users()]
            }
        except Exception as e:
            logger.error(f"Error getting system info: {e}")
            return {"error": str(e)}

    def get_process_info(self) -> Dict[str, Any]:
        """Get process information for the current application"""
        try:
            process = psutil.Process()
            with process.oneshot():
                memory_info = process.memory_info()
                memory_full_info = process.memory_full_info()
                cpu_times = process.cpu_times()
                io_counters = process.io_counters()
                num_fds = process.num_fds() if hasattr(process, 'num_fds') else None
                num_ctx_switches = process.num_ctx_switches()
                
                return {
                    "pid": process.pid,
                    "name": process.name(),
                    "status": process.status(),
                    "create_time": datetime.fromtimestamp(process.create_time()).isoformat(),
                    "cpu": {
                        "percent": process.cpu_percent(),
                        "times": {
                            "user": cpu_times.user,
                            "system": cpu_times.system,
                            "children_user": getattr(cpu_times, 'children_user', 0),
                            "children_system": getattr(cpu_times, 'children_system', 0)
                        }
                    },
                    "memory": {
                        "rss_bytes": memory_info.rss,
                        "vms_bytes": memory_info.vms,
                        "shared_bytes": memory_info.shared,
                        "text_bytes": memory_info.text,
                        "lib_bytes": memory_info.lib,
                        "data_bytes": memory_info.data,
                        "dirty_bytes": memory_info.dirty,
                        "uss_bytes": getattr(memory_full_info, 'uss', 0),
                        "pss_bytes": getattr(memory_full_info, 'pss', 0),
                        "swap_bytes": getattr(memory_full_info, 'swap', 0)
                    },
                    "io": {
                        "read_count": io_counters.read_count,
                        "write_count": io_counters.write_count,
                        "read_bytes": io_counters.read_bytes,
                        "write_bytes": io_counters.write_bytes
                    } if io_counters else {},
                    "context_switches": {
                        "voluntary": num_ctx_switches.voluntary,
                        "involuntary": num_ctx_switches.involuntary
                    },
                    "num_threads": process.num_threads(),
                    "num_fds": num_fds,
                    "open_files": len(process.open_files()),
                    "connections": len(process.connections())
                }
        except Exception as e:
            logger.error(f"Error getting process info: {e}")
            return {"error": str(e)}

    def get_docker_info(self) -> Dict[str, Any]:
        """Get Docker container information if running in container"""
        try:
            # Check if running in Docker
            if not os.path.exists('/.dockerenv'):
                return {"running_in_docker": False}
            
            docker_info = {"running_in_docker": True}
            
            # Try to get container info from environment
            container_id = os.getenv('HOSTNAME')
            if container_id:
                docker_info["container_id"] = container_id
            
            # Try to get more info from /proc/1/cgroup
            try:
                with open('/proc/1/cgroup', 'r') as f:
                    cgroup_content = f.read()
                    if 'docker' in cgroup_content:
                        docker_info["cgroup_info"] = "docker_container"
            except:
                pass
            
            return docker_info
        except Exception as e:
            logger.error(f"Error getting Docker info: {e}")
            return {"running_in_docker": False, "error": str(e)}

    def get_gpu_info(self) -> Dict[str, Any]:
        """Get GPU information if available"""
        try:
            gpu_info = {"available": False}
            
            # Try nvidia-smi first
            try:
                result = subprocess.run([
                    'nvidia-smi', 
                    '--query-gpu=index,name,memory.total,memory.used,memory.free,temperature.gpu,utilization.gpu,utilization.memory',
                    '--format=csv,noheader,nounits'
                ], capture_output=True, text=True, timeout=10)
                
                if result.returncode == 0:
                    gpu_info["available"] = True
                    gpu_info["vendor"] = "nvidia"
                    gpus = []
                    
                    for line in result.stdout.strip().split('\n'):
                        if line.strip():
                            parts = [part.strip() for part in line.split(',')]
                            if len(parts) >= 8:
                                gpus.append({
                                    "index": int(parts[0]),
                                    "name": parts[1],
                                    "memory_total_mb": int(parts[2]),
                                    "memory_used_mb": int(parts[3]),
                                    "memory_free_mb": int(parts[4]),
                                    "temperature_c": int(parts[5]),
                                    "utilization_gpu_percent": int(parts[6]),
                                    "utilization_memory_percent": int(parts[7])
                                })
                    
                    gpu_info["gpus"] = gpus
                    return gpu_info
            except (subprocess.TimeoutExpired, subprocess.SubprocessError, FileNotFoundError):
                pass
            
            # Try AMD ROCm
            try:
                if os.path.exists('/dev/kfd'):
                    gpu_info["available"] = True
                    gpu_info["vendor"] = "amd"
                    gpu_info["note"] = "AMD GPU detected via ROCm"
            except:
                pass
            
            return gpu_info
        except Exception as e:
            logger.error(f"Error getting GPU info: {e}")
            return {"available": False, "error": str(e)}

    def get_python_info(self) -> Dict[str, Any]:
        """Get Python runtime information"""
        return {
            "version": platform.python_version(),
            "implementation": platform.python_implementation(),
            "compiler": platform.python_compiler(),
            "build": platform.python_build(),
            "executable": sys.executable,
            "path": sys.path
        }

    def get_application_info(self) -> Dict[str, Any]:
        """Get application-specific information"""
        return {
            "uptime_seconds": self.get_uptime(),
            "uptime_human": str(timedelta(seconds=self.get_uptime())),
            "start_time": datetime.fromtimestamp(self.start_time).isoformat(),
            "current_time": datetime.utcnow().isoformat()
        }

    def get_uptime(self) -> float:
        """Get application uptime in seconds"""
        return time.time() - self.start_time

    def get_load_average(self) -> List[float]:
        """Get system load average"""
        try:
            return os.getloadavg()
        except:
            return [0, 0, 0]

    def _bytes_to_human(self, bytes_value: int) -> str:
        """Convert bytes to human-readable format"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_value < 1024.0:
                return f"{bytes_value:.2f} {unit}"
            bytes_value /= 1024.0
        return f"{bytes_value:.2f} PB"

# Global instance
system_collector = SystemInfoCollector()