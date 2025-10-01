import heapq
import time
import os
import graphviz
import glob

class PriorityQueue:
    # Mengelola 'open set' untuk mengakses node dengan prioritas terbaik (cost terendah) secara efisien.
    def __init__(self):
        # Menginisialisasi antrian dan indeks sebagai 'tie-breaker' untuk item dengan prioritas yang sama.
        self._queue = []
        self._index = 0

    def push(self, item, priority):
        # Menambahkan item ke antrian; heapq akan mengurutkannya secara otomatis berdasarkan prioritas.
        heapq.heappush(self._queue, (priority, self._index, item))
        self._index += 1

    def pop(self):
        # Mengambil dan menghapus item dengan prioritas tertinggi (nilai terendah) dari antrian.
        return heapq.heappop(self._queue)[-1]

    def is_empty(self):
        # Mengecek apakah antrian masih berisi item.
        return not self._queue

    def get_fringe_data(self):
        # Mengekstrak data fringe aktif untuk keperluan visualisasi.
        fringe_data = {}
        for priority, _, item in self._queue:
            node_name = item['node']
            g_cost = item['g_cost']
            fringe_data[node_name] = {'g': g_cost, 'f': priority}
        return fringe_data

def generate_step_image(step, graph_data, heuristic, current_node_data, open_set_data, closed_set, algorithm_type, folder, start_node, goal_node, final_path=None):
    # Membuat gambar PNG yang merepresentasikan keadaan algoritma pada satu langkah.
    current_node = current_node_data['node']
    path_taken = current_node_data['path']
    current_g_cost = current_node_data['g_cost']
    
    # Menyiapkan teks dinamis untuk judul gambar.
    fringe_str_list = []
    if algorithm_type == 'greedy':
        sorted_fringe = sorted(open_set_data.items(), key=lambda item: heuristic[item[0]])
        for node, data in sorted_fringe:
            fringe_str_list.append(f"{node}(h={heuristic[node]})")
    else: # A*
        sorted_fringe = sorted(open_set_data.items(), key=lambda item: item[1]['f'])
        for node, data in sorted_fringe:
            fringe_str_list.append(f"{node}(f={data['f']})")
    fringe_display = 'Pilihan Tersisa (Fringe): [' + ', '.join(fringe_str_list) + ']' if fringe_str_list else 'Fringe Kosong'

    # Membuat judul utama berdasarkan status pencarian.
    if final_path:
        title = (f"Algoritma: {algorithm_type.upper()} | SOLUSI FINAL DITEMUKAN\n"
                 f"Jalur Optimal: {' -> '.join(final_path)}\n"
                 f"Total Biaya: {current_g_cost}")
    else:
        reason = f"Memulai pencarian dari '{start_node}'."
        if step > 0:
            if algorithm_type == 'greedy':
                reason = f"Keputusan: Memilih '{current_node}' karena h={heuristic[current_node]} terendah."
            else: # A*
                current_f_cost = current_g_cost + heuristic[current_node]
                reason = f"Keputusan: Memilih '{current_node}' karena f={current_f_cost} terendah."
        title = (f"Algoritma: {algorithm_type.upper()} | Langkah: {step} | Mengeksplorasi: {current_node}\n"
                 f"{reason}\n{fringe_display}")

    # Menginisialisasi objek Graphviz.
    dot = graphviz.Graph(comment=f'Step {step}')
    dot.attr(rankdir='LR', label=title, fontsize='22', labelloc='t', fontname='Arial, Helvetica, sans-serif', 
             splines='line', overlap='false')

    # Membuat legenda visual.
    with dot.subgraph(name='cluster_legend') as c:
        c.attr(label='Legenda', color='black', style='rounded', fontname='Arial, Helvetica, sans-serif')
        c.attr('node', style='filled', fontname='Arial, Helvetica, sans-serif', shape='box', rounded='true')
        c.node('start_l', 'Mulai/Tujuan', shape='doublecircle', fillcolor='lightblue')
        c.node('current_l', 'Sedang Dieksplorasi', fillcolor='palegreen')
        c.node('fringe_l', 'Ada di Pilihan (Fringe)', fillcolor='lightgoldenrod')
        c.node('closed_l', 'Jalan Buntu / Dieksplorasi', fillcolor='mistyrose')
        c.node('path_l', 'Jalur Solusi Final', fillcolor='gold')
        c.edge('start_l', 'current_l', style='invis'); c.edge('current_l', 'fringe_l', style='invis')
        c.edge('fringe_l', 'closed_l', style='invis'); c.edge('closed_l', 'path_l', style='invis')

    # Menggambar dan mewarnai semua node berdasarkan statusnya saat ini.
    all_nodes_in_fringe = open_set_data.keys()
    for node in graph_data:
        style, fillcolor, shape = 'filled', 'whitesmoke', 'box'
        
        if final_path:
            if node in final_path: style, fillcolor = 'filled,bold', 'gold'
            elif node in closed_set: style, fillcolor = 'filled', 'mistyrose' 
        else:
            if node == current_node: style, fillcolor = 'filled,bold', 'palegreen'
            elif node in closed_set: style, fillcolor = 'filled', 'gainsboro'
            elif node in all_nodes_in_fringe: style, fillcolor = 'filled', 'lightgoldenrod'
        
        if node == start_node or node == goal_node:
            shape = 'doublecircle'
            if fillcolor not in ['gold', 'palegreen']: fillcolor = 'lightblue'
        
        label = f"{node}\nh={heuristic[node]}"
        if algorithm_type == 'astar':
            if node == current_node: label = f"📍 {node}\ng={current_g_cost}, h={heuristic[node]}\nf={current_g_cost + heuristic[node]}"
            elif node in open_set_data:
                g, f = open_set_data[node]['g'], open_set_data[node]['f']
                label = f"{node}\ng={g}, h={heuristic[node]}\nf={f}"
        
        dot.node(node, label, style=style, fillcolor=fillcolor, shape=shape, rounded='true', fontname='Arial, Helvetica, sans-serif')
    
    # Menggambar semua edge (koneksi).
    drawn_edges = set()
    for node, edges in graph_data.items():
        for neighbor, cost in edges:
            edge_pair_key = tuple(sorted((node, neighbor)))
            if edge_pair_key in drawn_edges:
                continue
            drawn_edges.add(edge_pair_key)

            edge_attrs = {'color': "gray50", 'penwidth': "1.0", 'style': "solid"}
            
            if final_path and node in final_path and neighbor in final_path and abs(final_path.index(neighbor) - final_path.index(node)) == 1:
                edge_attrs.update({'color': "blue", 'penwidth': "4.0", 'style': "bold"})
            elif not final_path and node in path_taken and neighbor in path_taken and abs(path_taken.index(neighbor) - path_taken.index(node)) == 1:
                edge_attrs.update({'color': "firebrick", 'penwidth': "2.5"})
            
            if abs(ord(neighbor) - ord(node)) > 8:
                edge_attrs['constraint'] = 'false'
                if edge_attrs['style'] == "solid": edge_attrs['style'] = 'dashed'
                
            dot.edge(node, neighbor, xlabel=str(cost), fontcolor="black", **edge_attrs)
            
    # Merender graf ke sebuah file.
    try:
        output_path = os.path.join(folder, f'step_{step:02d}')
        dot.render(output_path, format='png', cleanup=True, view=False)
    except Exception as e:
        print(f"\n[Peringatan] Gagal membuat gambar visualisasi. Error: {e}")

def search_and_visualize(graph, start, goal, heuristic, algorithm_type):
    # Menjalankan logika inti untuk algoritma pencarian yang ditentukan (Greedy atau A*).
    output_folder = f"{algorithm_type.lower()}_visual"
    os.makedirs(output_folder, exist_ok=True)
    clean_folder(output_folder) 
    start_time = time.perf_counter()
    
    closed_set = set()
    open_set = PriorityQueue()
    step_counter = 0
    
    start_node_data = {'node': start, 'path': [start], 'g_cost': 0}
    f_cost = heuristic[start] if algorithm_type == 'greedy' else start_node_data['g_cost'] + heuristic[start]
    open_set.push(start_node_data, f_cost)
    generate_step_image(step_counter, graph, heuristic, start_node_data, open_set.get_fringe_data(), closed_set, algorithm_type, output_folder, start, goal)

    # Loop pencarian utama: berlanjut selama masih ada node di open set.
    while not open_set.is_empty():
        current_node_data = open_set.pop()
        current_node = current_node_data['node']
        
        if current_node in closed_set: continue
        
        step_counter += 1
        generate_step_image(step_counter, graph, heuristic, current_node_data, open_set.get_fringe_data(), closed_set, algorithm_type, output_folder, start, goal)
        closed_set.add(current_node)

        if current_node == goal:
            end_time = time.perf_counter()
            generate_step_image(step_counter + 1, graph, heuristic, current_node_data, {}, closed_set, algorithm_type, output_folder, start, goal, final_path=current_node_data['path'])
            print(f"Goal ditemukan! Visualisasi detail disimpan di folder '{output_folder}'")
            return current_node_data['path'], current_node_data['g_cost'], end_time - start_time

        for neighbor, distance in graph.get(current_node, []):
            if neighbor not in closed_set:
                new_g_cost = current_node_data['g_cost'] + distance
                new_path = current_node_data['path'] + [neighbor]
                neighbor_data = {'node': neighbor, 'path': new_path, 'g_cost': new_g_cost}
                f_cost = heuristic[neighbor] if algorithm_type == 'greedy' else new_g_cost + heuristic[neighbor]
                open_set.push(neighbor_data, f_cost)

    end_time = time.perf_counter()
    return None, None, end_time - start_time

# Data untuk skenario 'The Crossroads'.
crossroads_graph = {
    'A': [('B', 5), ('C', 6), ('D', 4)], 'B': [('A', 5), ('E', 7), ('F', 8)],
    'C': [('A', 6), ('F', 7), ('G', 9)], 'D': [('A', 4), ('G', 6), ('H', 8)],
    'E': [('B', 7), ('I', 10), ('G', 6)], 'F': [('B', 8), ('C', 7), ('J', 6), ('K', 12)],
    'G': [('C', 9), ('D', 6), ('K', 5), ('E', 6)], 'H': [('D', 8), ('L', 7), ('K', 7)],
    'I': [('E', 10), ('M', 5), ('L', 5)], 'J': [('F', 6), ('M', 4), ('N', 9), ('L', 8)],
    'K': [('F', 12), ('G', 5), ('N', 4), ('H', 7)], 'L': [('H', 7), ('O', 15), ('I', 5), ('J', 8)],
    'M': [('I', 5), ('J', 4), ('N', 3), ('O', 10)], 'N': [('J', 9), ('K', 4), ('M', 3), ('O', 3)],
    'O': [('L', 15), ('M', 10), ('N', 3)]
}
crossroads_heuristic = {
    'A': 20, 'B': 7, 'C': 13, 'D': 9, 'E': 11, 'F': 17, 'G': 12, 'H': 4, 'I': 3,
    'J': 6, 'K': 7, 'L': 8, 'M': 10, 'N': 14, 'O': 0
}

def clean_folder(folder_path):
    # Menghapus semua file PNG di folder sebelum eksekusi baru.
    print(f"Membersihkan folder: {folder_path}...")
    try:
        files = glob.glob(os.path.join(folder_path, '*.png'))
        for f in files:
            os.remove(f)
    except Exception as e:
        print(f"Error saat membersihkan folder: {e}")

def clear_screen():
    # Membersihkan layar konsol agar antarmuka lebih rapi.
    os.system('cls' if os.name == 'nt' else 'clear')

if __name__ == "__main__":
    node_list = list(crossroads_graph.keys())
    # Loop program utama untuk memungkinkan demo dijalankan berulang kali.
    while True:
        clear_screen()
        print("="*50)
        print("      PROGRAM DEMO ALGORITMA INFORMED SEARCH")
        print("="*50)
        print("Skenario: 'The Crossroads'")
        print("Node Tersedia:", sorted(node_list))
        
        start_input = input(f"\nMasukkan Node Awal (default: A): ").strip().upper() or 'A'
        goal_input = input(f"Masukkan Node Tujuan (default: O): ").strip().upper() or 'O'

        if start_input not in crossroads_graph or goal_input not in crossroads_graph:
            print(f"\n[Error] Node tidak valid. Menggunakan nilai default A -> O.")
            start_input, goal_input = 'A', 'O'
        
        print("\n--- MENJALANKAN GREEDY BEST-FIRST SEARCH ---")
        greedy_result = search_and_visualize(crossroads_graph, start_input, goal_input, crossroads_heuristic, 'greedy')
        
        print("\n--- MENJALANKAN A* SEARCH ---")
        astar_result = search_and_visualize(crossroads_graph, start_input, goal_input, crossroads_heuristic, 'astar')
        
        # Menyiapkan dan menampilkan tabel perbandingan hasil.
        col1_width, col2_width, col3_width = 18, 45, 45
        total_width = col1_width + col2_width + col3_width + 10
        print("\n\n" + "="*total_width)
        results_title = "HASIL FINAL PERBANDINGAN"
        print(f"{results_title:^{total_width}}")
        print("="*total_width)
        
        g_path, g_cost, g_time = greedy_result
        a_path, a_cost, a_time = astar_result
        g_cost_str = str(g_cost) if g_cost is not None else 'Gagal'
        a_cost_str = str(a_cost) if a_cost is not None else 'Gagal'
        g_time_str = f"{g_time:.6f} s"
        a_time_str = f"{a_time:.6f} s"
        g_path_str = ' -> '.join(g_path) if g_path else 'Tidak ada'
        a_path_str = ' -> '.join(a_path) if a_path else 'Tidak ada'
        
        g_optimal = "N/A"
        if g_cost is not None and a_cost is not None:
            g_optimal = "Ya (Optimal)" if g_cost == a_cost else "Tidak (Sub-optimal)"
        elif g_cost is None:
            g_optimal = "N/A"

        print(f"| {'Kriteria':<{col1_width}} | {'Greedy Best-First':<{col2_width}} | {'A* Search':<{col3_width}} |")
        print(f"|{'-'*(col1_width+2)}|{'-'*(col2_width+2)}|{'-'*(col3_width+2)}|")
        print(f"| {'Biaya Optimal?':<{col1_width}} | {g_optimal:<{col2_width}} | {'Ya (Optimal)':<{col3_width}} |")
        print(f"| {'Total Biaya':<{col1_width}} | {g_cost_str:<{col2_width}} | {a_cost_str:<{col3_width}} |")
        print(f"| {'Waktu Eksekusi':<{col1_width}} | {g_time_str:<{col2_width}} | {a_time_str:<{col3_width}} |")
        print(f"| {'Jalur Ditemukan':<{col1_width}} | {g_path_str:<{col2_width}} | {a_path_str:<{col3_width}} |")
        print("="*total_width)
                
        try_again = input("\nJalankan demo lagi? (y/n): ").strip().lower()
        if try_again != 'y': break
    
    print("\nProgram selesai. Terima kasih!")