    except KeyError as e:
                print(f"ERRO DE CHAVE na linha {cmd.get('linha')}: A chave {e} não existe no dicionário do comando!")
                break # Para a execução pois o dicionário está mal formado
            except Exception as e:
                print(f"ERRO INESPERADO no comando {i}: {e}")
                break