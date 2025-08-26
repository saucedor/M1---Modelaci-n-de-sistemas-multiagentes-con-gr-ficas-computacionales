import mesa 

from mesa import Agent, Model
from mesa.space import SingleGrid
from mesa.time import RandomActivation  
from mesa.datacollection import DataCollector
import matplotlib.pyplot as plt

class Explorador(Agent):
    def __init__(self, unique_id, model, energy=100, recargas_totales=0, security_margin=5, recursos_recolectados= 0, recurso_recolectado=False,):
        super().__init__(model)
        self.unique_id = unique_id
        self.energy = energy
        self.recargas_totales = recargas_totales
        self.security_margin = security_margin
        self.recursos_recolectados = recursos_recolectados
        self.recurso_recolectado = recurso_recolectado  

    # Calcular distancia a la base 
    def calcular_distancia_a_base(self):
        """Calcula distancia Manhattan a la base"""
        mi_x, mi_y = self.pos
        base_x, base_y = self.model.base_pos
        return abs(mi_x - base_x) + abs(mi_y - base_y)
    
    # Determinar si debe regresar a la base
    def necesito_volver(self):
        """Determina si NECESITO volver por energía baja"""
        distancia = self.calcular_distancia_a_base()
        energia_minima_necesaria = distancia + self.security_margin
        
        # Debug para entender
        print(f"    Debug: Energía={self.energy}, Distancia={distancia}, Mínimo={energia_minima_necesaria}")
        
        # Necesito volver si NO tengo suficiente energía
        necesito = self.energy <= energia_minima_necesaria
        print(f"    ¿Necesito volver? {necesito}")
        
        return necesito
    
    # Logica del agente en cada paso
    def step(self):
        print(f"\n--- Explorador {self.unique_id} en {self.pos} ---")
        print(f"  Energía: {self.energy}")
        print(f"  Distancia a base: {self.calcular_distancia_a_base()}")
        print(f"  Llevando recurso: {self.recurso_recolectado}")

        # Prioridad de decisiones:
        # 1. Si llevo recurso -> ir a base
        # 2. Si me estoy quedando sin energía -> ir a base
        # 3. Si no -> explorar

        if self.recurso_recolectado:
            print("  Acción: Llevando recurso a base")
            self.mover_hacia_base()
        elif self.necesito_volver():
            print("  ⚠️ Acción: Volviendo por energía baja!")
            self.mover_hacia_base()
        else:
            print("  Acción: Explorando")
            self.explorar()

    def explorar(self):
        vecinos_posibles = self.model.grid.get_neighborhood(
            self.pos,           # Mi posición actual
            moore=False,        # False = 4 direcciones (arriba, abajo, izq, der)
                                # True = 8 direcciones (incluye diagonales)
            include_center=False  # No incluir donde estoy parado
        )

        celdas_vacias = [] #Celdas donde me puedo mover
        celdas_ocupadas = [] #Celdas donde no me puedo mover
        celdas_con_recursos = [] #Celdas con recursos

        for celda in vecinos_posibles:
            if self.model.grid.is_cell_empty(celda):
                celdas_vacias.append(celda)
            
            else:  # Si NO está vacía, veamos qué hay
                contenido = self.model.grid.get_cell_list_contents([celda])
                if contenido:  # Si hay algo
                    agente = contenido[0]
                    if isinstance(agente, Recursos):
                        celdas_con_recursos.append(celda)
                    else:
                        celdas_ocupadas.append(celda)
                        
        # Si hay recursos, moverse a la celda con recurso
        if celdas_con_recursos and not self.recurso_recolectado:
            nueva_posicion = self.random.choice(celdas_con_recursos)
        
            # PRIMERO: Quitar el recurso
            recurso = self.model.grid.get_cell_list_contents([nueva_posicion])[0]
            self.model.grid.remove_agent(recurso) 
        
            # DESPUÉS: Mover agente ahí
            self.model.grid.move_agent(self, nueva_posicion)  
        
            # Manejo de energía
            self.energy -= 1
            self.recurso_recolectado = True
            print(f"  Explorador {self.unique_id} recogió recurso en {nueva_posicion}")

        # Si hay celdas vacías, moverse
        elif celdas_vacias:
            nueva_posicion = self.random.choice(celdas_vacias)
            self.model.grid.move_agent(self, nueva_posicion)
            print( "Celdas ocupadas:", celdas_ocupadas)
            print(f"Explorador {self.unique_id} se movió a {nueva_posicion}")

            # Manejo de energía
            self.energy -= 1

        # Si está rodeado de agentes, no puede moverse
        else:
            print(f"Explorador {self.unique_id} no puede moverse (atrapado)")
            print( "Celdas ocupadas:", celdas_ocupadas)

    def mover_hacia_base(self):
        mi_x, mi_y = self.pos
        base_x, base_y = self.model.base_pos
        
        # NUEVO: ¿Estoy AL LADO de la base?
        vecinos_de_mi_posicion = self.model.grid.get_neighborhood(
            self.pos, moore=False, include_center=False
        )
        
        # Si la base está en mis vecinos, puedo entregar
        if self.model.base_pos in vecinos_de_mi_posicion:
            print(f"  Explorador {self.unique_id} está junto a la base!")
            self.entregar_recurso()
            return
        
        # Si no, moverme hacia la base
        vecinos = self.model.grid.get_neighborhood(
            self.pos, moore=False, include_center=False
        )
        
        mejor_vecino = None
        mejor_distancia = float('inf')
        
        for vecino in vecinos:
            # Solo considerar celdas vacías (la base ya no es problema)
            if self.model.grid.is_cell_empty(vecino):
                vx, vy = vecino
                distancia = abs(vx - base_x) + abs(vy - base_y)
                if distancia < mejor_distancia:
                    mejor_distancia = distancia
                    mejor_vecino = vecino
        
        if mejor_vecino:
            self.model.grid.move_agent(self, mejor_vecino)
            self.energy -= 1
            print(f"  Explorador {self.unique_id} yendo a base (distancia: {mejor_distancia})")
        else:
            print(f"  Explorador {self.unique_id} no puede acercarse más a la base")
            
    def entregar_recurso(self):
        self.recurso_recolectado = False
        self.recursos_recolectados += 1
        self.energy = 100  # Recargar energía
        self.recargas_totales += 1
        print(f"Explorador {self.unique_id} entregó recurso y recargó energía")

class Recursos(Agent):
    def __init__(self, unique_id, model):
        super().__init__(model)
        self.unique_id = unique_id

    def step(self):
        pass  

class Base(Agent):
    def __init__(self, unique_id, model):
        super().__init__(model)
        self.unique_id = unique_id

    def step(self):
        pass
    
def visualizar_grid(modelo):
    for y in range(modelo.grid.height - 1, -1, -1):
        fila = []
        for x in range(modelo.grid.width):
            if modelo.grid.is_cell_empty((x, y)):
                fila.append(".")
            else:
                agente = modelo.grid[x][y]
                if isinstance(agente, Recursos):
                    fila.append("R")  # R para recursos
                elif isinstance(agente, Explorador):
                    if agente.recurso_recolectado:
                        fila.append("E")  # Explorador con recurso
                    else:
                        fila.append("e")  # Explorador sin recurso
                elif isinstance(agente, Base):
                    fila.append("B")  # B para base
        print(" ".join(fila))

    print("\nLeyenda:")
    print("  B = Base")
    print("  R = Recurso")
    print("  E = Explorador con recurso")
    print("  e = Explorador sin recurso")
    print("  . = Vacío")
    print("="*30)

def contar_recursos_en_grid(model):
    """Cuenta recursos que quedan en el grid"""
    contador = 0
    for x in range(model.grid.width):
        for y in range(model.grid.height):
            contenido = model.grid.get_cell_list_contents([(x, y)])
            if contenido and isinstance(contenido[0], Recursos):
                contador += 1
    return contador

def suma_recursos_recolectados(model):
    """Suma total de recursos recolectados por todos los agentes"""
    total = 0
    for agent in model.schedule.agents:
        if isinstance(agent, Explorador):
            total += agent.recursos_recolectados
    return total

def promedio_recargas(model):
    """Promedio de recargas por explorador"""
    recargas = []
    for agent in model.schedule.agents:
        if isinstance(agent, Explorador):
            recargas.append(agent.recargas_totales)
    return sum(recargas) / len(recargas) if recargas else 0

class MundoConEspacio(Model):
    def __init__(self, ancho=11, alto=11):
        super().__init__()
        self.grid = SingleGrid(ancho, alto, torus=False)
        self.schedule = RandomActivation(self) 

        # Guardar posición de la base
        self.base_pos = (ancho // 2, alto // 2)
        
        # Colocar base
        base = Base("B1", self)
        self.grid.place_agent(base, self.base_pos)       

        id_counter = 0  # Contador único para IDs

        # Crear recursos y colocarlos
        for i in range(20):
            recurso = Recursos(f"R{id_counter}", self)  # ID único con R
            
            # Buscar celda vacía
            celdas_vacias = list(self.grid.empties)
            if celdas_vacias:
                celda = self.random.choice(celdas_vacias)
                self.grid.place_agent(recurso, celda)
                # NO lo agregamos al schedule
                print(f"Recurso R{id_counter} en {celda}")
            id_counter += 1
        
        # Crear exploradores y colocarlos
        for i in range(5):
            explorador = Explorador(f"E{i}", self)  # ID único con E
            
            celdas_vacias = list(self.grid.empties)
            if celdas_vacias:
                celda = self.random.choice(celdas_vacias)
                self.grid.place_agent(explorador, celda)
                self.schedule.add(explorador)  
                print(f"Explorador E{i} en {celda}")
            
        ''' Configuración DataCollector '''
        self.pasos_totales = 0
        self.todos_recursos_recolectados = False
        self.recursos_iniciales = 20

        self.datacollector = DataCollector(
            model_reporters={
                "Pasos": lambda m: m.pasos_totales,
                "Recursos_Restantes": contar_recursos_en_grid,
                "Total_Recursos_Recolectados": suma_recursos_recolectados,
                "Promedio_Recargas": promedio_recargas,
            },
            agent_reporters={
                "Recursos_Individuales": "recursos_recolectados",
                "Recargas_Individuales": "recargas_totales",
                "Energia": "energy"
            }
        )
        self.datacollector.collect(self)

    def step(self):
        self.pasos_totales += 1
        self.schedule.step()
        self.datacollector.collect(self)
        
        # Verificar si terminamos
        if contar_recursos_en_grid(self) == 0:
            self.todos_recursos_recolectados = True
            print(f"\n¡TODOS LOS RECURSOS RECOLECTADOS EN {self.pasos_totales} PASOS!")

modelo = MundoConEspacio()

# Mostrar estado inicial
print("ESTADO INICIAL:")
visualizar_grid(modelo)

# Ejecución del modelo

# Ejecutar simulación hasta completar

# Ejecutar hasta recolectar todo o máximo 350 pasos
for i in range(350):
    modelo.step()
    
    visualizar_grid(modelo)

    # Mostrar progreso cada 20 pasos
    if i % 20 == 0:
        restantes = contar_recursos_en_grid(modelo)
        print(f"Paso {i}: {restantes} recursos restantes")
    
    # Terminar si ya se recolectó todo
    if modelo.todos_recursos_recolectados:
        break

# Mostrar estado final
print("\nESTADO FINAL:")
visualizar_grid(modelo)

# 1. NÚMERO DE PASOS PARA RECOLECTAR TODO
print(f"Pasos totales: {modelo.pasos_totales}")

# 2. RECURSOS POR CADA AGENTE
print("\nRecursos recolectados por agente:")
for agent in modelo.schedule.agents:
    if isinstance(agent, Explorador):
        print(f"  Explorador {agent.unique_id}: {agent.recursos_recolectados} recursos")

# 3. RECARGAS POR CADA AGENTE
print("\nRecargas por agente:")
for agent in modelo.schedule.agents:
    if isinstance(agent, Explorador):
        print(f"  Explorador {agent.unique_id}: {agent.recargas_totales} recargas")

# Obtener DataFrame con todos los datos
datos = modelo.datacollector.get_model_vars_dataframe()
datos_agentes = modelo.datacollector.get_agent_vars_dataframe()

# Estadísticas finales
print("\nEstadísticas finales:")
print(f"  Promedio recursos/agente: {suma_recursos_recolectados(modelo)/5:.1f}")
print(f"  Promedio recargas/agente: {promedio_recargas(modelo):.1f}")
print(f"  Eficiencia: {modelo.recursos_iniciales/modelo.pasos_totales:.2f} recursos/paso")

# Visualizar datos con matplotlib

# Gráfica de progreso
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

# Recursos en el tiempo
ax1.plot(datos.index, datos["Recursos_Restantes"], 'r-', label="Restantes")
ax1.plot(datos.index, datos["Total_Recursos_Recolectados"], 'g-', label="Recolectados")
ax1.set_xlabel("Pasos")
ax1.set_ylabel("Recursos")
ax1.set_title("Progreso de Recolección")
ax1.legend()
ax1.grid(True)

# Recargas promedio
ax2.plot(datos.index, datos["Promedio_Recargas"], 'b-')
ax2.set_xlabel("Pasos")
ax2.set_ylabel("Recargas Promedio")
ax2.set_title("Recargas por Explorador")
ax2.grid(True)

plt.tight_layout()
plt.show()